"""Cost tracking middleware for monitoring API usage."""

from typing import Any, Callable
from dataclasses import dataclass, field
from datetime import datetime

from ..config import get_settings

settings = get_settings()


# Pricing per 1M tokens (as of 2024)
MODEL_PRICING = {
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    "gpt-4": {"input": 30.00, "output": 60.00},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "claude-3-opus": {"input": 15.00, "output": 75.00},
    "claude-3-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
    "text-embedding-3-small": {"input": 0.02, "output": 0.0},
    "text-embedding-3-large": {"input": 0.13, "output": 0.0},
}


@dataclass
class UsageMetrics:
    """Token usage metrics."""
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    model: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class CostMetrics:
    """Cost metrics for a session."""
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    model_costs: dict[str, float] = field(default_factory=dict)
    api_calls: int = 0


def calculate_cost(
    input_tokens: int,
    output_tokens: int,
    model: str = "gpt-4o-mini",
) -> float:
    """Calculate cost for token usage.

    Args:
        input_tokens: Number of input tokens.
        output_tokens: Number of output tokens.
        model: Model name.

    Returns:
        Cost in USD.
    """
    pricing = MODEL_PRICING.get(model, MODEL_PRICING["gpt-4o-mini"])
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    return input_cost + output_cost


class CostTrackingMiddleware:
    """Middleware for tracking API costs.

    Monitors token usage and emits alerts when costs exceed thresholds.
    """

    def __init__(
        self,
        alert_threshold: float = None,
        on_alert: Callable[[float, float], None] = None,
    ):
        """Initialize cost tracking middleware.

        Args:
            alert_threshold: Cost threshold for alerts.
            on_alert: Callback when threshold is exceeded.
        """
        self.alert_threshold = alert_threshold or settings.cost_alert_threshold
        self.on_alert = on_alert or self._default_alert
        self.metrics = CostMetrics()
        self._alert_emitted = False

    def _default_alert(self, current_cost: float, threshold: float) -> None:
        """Default alert handler."""
        print(f"COST ALERT: Session cost ${current_cost:.4f} exceeds threshold ${threshold:.2f}")

    def record_usage(
        self,
        input_tokens: int,
        output_tokens: int,
        model: str = "gpt-4o-mini",
    ) -> CostMetrics:
        """Record token usage and update metrics.

        Args:
            input_tokens: Number of input tokens.
            output_tokens: Number of output tokens.
            model: Model name.

        Returns:
            Updated cost metrics.
        """
        cost = calculate_cost(input_tokens, output_tokens, model)

        self.metrics.total_input_tokens += input_tokens
        self.metrics.total_output_tokens += output_tokens
        self.metrics.total_tokens += input_tokens + output_tokens
        self.metrics.total_cost += cost
        self.metrics.api_calls += 1

        # Track per-model costs
        if model not in self.metrics.model_costs:
            self.metrics.model_costs[model] = 0.0
        self.metrics.model_costs[model] += cost

        # Check threshold
        if self.metrics.total_cost >= self.alert_threshold and not self._alert_emitted:
            self._alert_emitted = True
            self.on_alert(self.metrics.total_cost, self.alert_threshold)

        return self.metrics

    def get_metrics(self) -> CostMetrics:
        """Get current cost metrics.

        Returns:
            Current cost metrics.
        """
        return self.metrics

    def reset(self) -> None:
        """Reset metrics for a new session."""
        self.metrics = CostMetrics()
        self._alert_emitted = False

    def to_state(self) -> dict[str, Any]:
        """Convert metrics to state update.

        Returns:
            Dictionary for state update.
        """
        return {
            "session_tokens": self.metrics.total_tokens,
            "session_cost": self.metrics.total_cost,
        }
