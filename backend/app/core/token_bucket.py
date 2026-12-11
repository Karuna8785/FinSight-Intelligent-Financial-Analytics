"""Token-bucket rate limiter with per-tenant burst capacity."""

from __future__ import annotations

from dataclasses import dataclass
import time


@dataclass
class _BucketState:
    tokens: float
    last_refill: float


class TokenBucketLimiter:
    """In-memory token-bucket rate limiter keyed by tenant or API key."""

    def __init__(self, capacity: float = 10.0, refill_rate_per_sec: float = 2.0) -> None:
        self.capacity = capacity
        self.refill_rate_per_sec = refill_rate_per_sec
        self._buckets: dict[str, _BucketState] = {}

    def allow(self, key: str, cost: float = 1.0, now: float | None = None) -> bool:
        """Consume *cost* tokens for *key* if available, returning True if permitted."""
        ts = now if now is not None else time.monotonic()
        state = self._buckets.get(key)
        if state is None:
            state = _BucketState(tokens=self.capacity, last_refill=ts)
            self._buckets[key] = state
        else:
            elapsed = max(ts - state.last_refill, 0.0)
            state.tokens = min(self.capacity, state.tokens + elapsed * self.refill_rate_per_sec)
            state.last_refill = ts

        if state.tokens >= cost:
            state.tokens -= cost
            return True
        return False
