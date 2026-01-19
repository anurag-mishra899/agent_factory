"""Retry middleware with exponential backoff."""

import asyncio
import random
from typing import TypeVar, Callable, Any
from functools import wraps

T = TypeVar("T")


class RetryError(Exception):
    """Error raised when all retries are exhausted."""

    def __init__(self, message: str, last_error: Exception):
        super().__init__(message)
        self.last_error = last_error


def calculate_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    exponential_base: float = 2.0,
    jitter: bool = True,
) -> float:
    """Calculate backoff delay with exponential growth and jitter.

    Args:
        attempt: Current attempt number (0-indexed).
        base_delay: Base delay in seconds.
        max_delay: Maximum delay in seconds.
        exponential_base: Base for exponential growth.
        jitter: Whether to add random jitter.

    Returns:
        Delay in seconds.
    """
    delay = min(base_delay * (exponential_base ** attempt), max_delay)

    if jitter:
        delay = delay * (0.5 + random.random())

    return delay


def is_retryable_error(error: Exception) -> bool:
    """Determine if an error is retryable.

    Args:
        error: The exception to check.

    Returns:
        True if the error is retryable.
    """
    retryable_types = (
        TimeoutError,
        ConnectionError,
        asyncio.TimeoutError,
    )

    if isinstance(error, retryable_types):
        return True

    # Check for rate limit errors (common in API responses)
    error_str = str(error).lower()
    if "rate limit" in error_str or "429" in error_str:
        return True

    if "timeout" in error_str:
        return True

    if "connection" in error_str:
        return True

    return False


async def with_retry(
    func: Callable[..., T],
    *args,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retryable_check: Callable[[Exception], bool] = None,
    **kwargs,
) -> T:
    """Execute a function with retry logic.

    Args:
        func: Async function to execute.
        *args: Positional arguments for func.
        max_retries: Maximum number of retry attempts.
        base_delay: Base delay between retries.
        max_delay: Maximum delay between retries.
        retryable_check: Custom function to check if error is retryable.
        **kwargs: Keyword arguments for func.

    Returns:
        Result from func.

    Raises:
        RetryError: When all retries are exhausted.
    """
    retryable_check = retryable_check or is_retryable_error
    last_error = None

    for attempt in range(max_retries + 1):
        try:
            if asyncio.iscoroutinefunction(func):
                return await func(*args, **kwargs)
            else:
                return func(*args, **kwargs)
        except Exception as e:
            last_error = e

            if attempt >= max_retries or not retryable_check(e):
                raise

            delay = calculate_backoff(attempt, base_delay, max_delay)
            await asyncio.sleep(delay)

    raise RetryError(f"All {max_retries} retries exhausted", last_error)


def retry_decorator(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
):
    """Decorator for adding retry logic to functions.

    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Base delay between retries.
        max_delay: Maximum delay between retries.

    Returns:
        Decorator function.
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            return await with_retry(
                func, *args,
                max_retries=max_retries,
                base_delay=base_delay,
                max_delay=max_delay,
                **kwargs,
            )

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            return asyncio.run(with_retry(
                func, *args,
                max_retries=max_retries,
                base_delay=base_delay,
                max_delay=max_delay,
                **kwargs,
            ))

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


class RetryMiddleware:
    """Middleware for applying retry logic to operations."""

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ):
        """Initialize retry middleware.

        Args:
            max_retries: Maximum number of retry attempts.
            base_delay: Base delay between retries.
            max_delay: Maximum delay between retries.
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

    async def execute(
        self,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> T:
        """Execute a function with retry logic.

        Args:
            func: Function to execute.
            *args: Positional arguments.
            **kwargs: Keyword arguments.

        Returns:
            Result from func.
        """
        return await with_retry(
            func, *args,
            max_retries=self.max_retries,
            base_delay=self.base_delay,
            max_delay=self.max_delay,
            **kwargs,
        )
