"""External gateway circuit breaker state machine."""

from __future__ import annotations

import time


class CircuitBreaker:
    """Three-state (closed, open, half_open) circuit breaker for external gateways."""

    def __init__(self, failure_threshold: int = 3, recovery_seconds: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_seconds = recovery_seconds
        self.failure_count = 0
        self.state = "closed"
        self.opened_at: float | None = None

    def allow_request(self, now: float | None = None) -> bool:
        """Return True if a downstream call is permitted at *now*."""
        ts = now if now is not None else time.monotonic()
        if self.state == "open":
            if self.opened_at is not None and (ts - self.opened_at) >= self.recovery_seconds:
                self.state = "half_open"
                return True
            return False
        return True

    def record_success(self) -> None:
        """Reset breaker back to closed state."""
        self.failure_count = 0
        self.state = "closed"
        self.opened_at = None

    def record_failure(self, now: float | None = None) -> None:
        """Increment failure count and trip open if threshold reached."""
        ts = now if now is not None else time.monotonic()
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold or self.state == "half_open":
            self.state = "open"
            self.opened_at = ts
