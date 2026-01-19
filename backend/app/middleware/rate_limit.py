"""Rate limiting middleware for tool execution."""

import asyncio
import time
from collections import defaultdict
from typing import Any, Callable, TypeVar
from dataclasses import dataclass, field
from functools import wraps

T = TypeVar("T")


@dataclass
class RateLimitConfig:
    """Configuration for rate limiting."""
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    burst_limit: int = 10


@dataclass
class RateLimitState:
    """State tracking for rate limiting."""
    minute_requests: list[float] = field(default_factory=list)
    hour_requests: list[float] = field(default_factory=list)
    last_request: float = 0.0


class RateLimitExceeded(Exception):
    """Exception raised when rate limit is exceeded."""

    def __init__(self, message: str, retry_after: float):
        super().__init__(message)
        self.retry_after = retry_after


class RateLimiter:
    """Token bucket rate limiter with sliding window."""

    def __init__(self, config: RateLimitConfig = None):
        """Initialize rate limiter.

        Args:
            config: Rate limit configuration.
        """
        self.config = config or RateLimitConfig()
        self._states: dict[str, RateLimitState] = defaultdict(RateLimitState)
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    def _clean_old_requests(self, state: RateLimitState, now: float) -> None:
        """Remove expired request timestamps.

        Args:
            state: Rate limit state to clean.
            now: Current timestamp.
        """
        minute_ago = now - 60
        hour_ago = now - 3600

        state.minute_requests = [t for t in state.minute_requests if t > minute_ago]
        state.hour_requests = [t for t in state.hour_requests if t > hour_ago]

    def check_limit(self, key: str) -> tuple[bool, float]:
        """Check if request is within rate limits.

        Args:
            key: Rate limit key (e.g., tool name).

        Returns:
            Tuple of (is_allowed, retry_after_seconds).
        """
        now = time.time()
        state = self._states[key]
        self._clean_old_requests(state, now)

        # Check minute limit
        if len(state.minute_requests) >= self.config.requests_per_minute:
            oldest = min(state.minute_requests) if state.minute_requests else now
            retry_after = 60 - (now - oldest)
            return False, max(0.1, retry_after)

        # Check hour limit
        if len(state.hour_requests) >= self.config.requests_per_hour:
            oldest = min(state.hour_requests) if state.hour_requests else now
            retry_after = 3600 - (now - oldest)
            return False, max(0.1, retry_after)

        # Check burst limit (rapid requests)
        if state.last_request > 0:
            time_since_last = now - state.last_request
            min_interval = 1.0 / self.config.burst_limit
            if time_since_last < min_interval:
                return False, min_interval - time_since_last

        return True, 0.0

    def record_request(self, key: str) -> None:
        """Record a request.

        Args:
            key: Rate limit key.
        """
        now = time.time()
        state = self._states[key]
        state.minute_requests.append(now)
        state.hour_requests.append(now)
        state.last_request = now

    async def acquire(self, key: str, wait: bool = True) -> bool:
        """Acquire permission to make a request.

        Args:
            key: Rate limit key.
            wait: Whether to wait if rate limited.

        Returns:
            True if acquired, False if rate limited and not waiting.

        Raises:
            RateLimitExceeded: If rate limited and not waiting.
        """
        async with self._locks[key]:
            is_allowed, retry_after = self.check_limit(key)

            if is_allowed:
                self.record_request(key)
                return True

            if wait:
                await asyncio.sleep(retry_after)
                self.record_request(key)
                return True
            else:
                raise RateLimitExceeded(
                    f"Rate limit exceeded for {key}",
                    retry_after,
                )

    def get_status(self, key: str) -> dict[str, Any]:
        """Get current rate limit status.

        Args:
            key: Rate limit key.

        Returns:
            Status dictionary.
        """
        now = time.time()
        state = self._states[key]
        self._clean_old_requests(state, now)

        return {
            "key": key,
            "minute_remaining": max(0, self.config.requests_per_minute - len(state.minute_requests)),
            "hour_remaining": max(0, self.config.requests_per_hour - len(state.hour_requests)),
            "minute_requests": len(state.minute_requests),
            "hour_requests": len(state.hour_requests),
        }


# Global rate limiter instance
rate_limiter = RateLimiter()


class RateLimitMiddleware:
    """Middleware for applying rate limits to tool execution."""

    def __init__(self, limiter: RateLimiter = None):
        """Initialize rate limit middleware.

        Args:
            limiter: Rate limiter instance.
        """
        self.limiter = limiter or rate_limiter

    async def execute(
        self,
        tool_name: str,
        func: Callable[..., T],
        *args,
        wait: bool = True,
        **kwargs,
    ) -> T:
        """Execute a function with rate limiting.

        Args:
            tool_name: Name of the tool for rate limiting.
            func: Function to execute.
            *args: Positional arguments.
            wait: Whether to wait if rate limited.
            **kwargs: Keyword arguments.

        Returns:
            Result from func.
        """
        await self.limiter.acquire(tool_name, wait=wait)

        if asyncio.iscoroutinefunction(func):
            return await func(*args, **kwargs)
        return func(*args, **kwargs)


def rate_limited(key: str = None, wait: bool = True):
    """Decorator for adding rate limiting to functions.

    Args:
        key: Rate limit key (defaults to function name).
        wait: Whether to wait if rate limited.

    Returns:
        Decorator function.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        limit_key = key or func.__name__

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            await rate_limiter.acquire(limit_key, wait=wait)
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            asyncio.run(rate_limiter.acquire(limit_key, wait=wait))
            return func(*args, **kwargs)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
