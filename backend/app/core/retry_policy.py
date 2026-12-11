"""Exponential backoff with bounded jitter retry policy."""

from __future__ import annotations

from collections.abc import Callable
import random
from typing import TypeVar

T = TypeVar("T")


def compute_backoff_seconds(
    attempt: int,
    base_delay: float = 0.5,
    max_delay: float = 30.0,
    jitter_seed: int | None = None,
) -> float:
    """Compute bounded exponential backoff with full jitter for *attempt* (0-indexed)."""
    exp = min(max_delay, base_delay * (2**attempt))
    rng = random.Random(jitter_seed) if jitter_seed is not None else random
    return round(rng.uniform(0.0, exp), 4)


def execute_with_retries(
    fn: Callable[[], T],
    max_attempts: int = 3,
    retryable_exceptions: tuple[type[Exception], ...] = (RuntimeError,),
) -> T:
    """Execute *fn* up to *max_attempts* times on *retryable_exceptions*."""
    last_exc: Exception | None = None
    for _attempt in range(max_attempts):
        try:
            return fn()
        except retryable_exceptions as exc:
            last_exc = exc
    assert last_exc is not None
    raise last_exc
