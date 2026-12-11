"""Deterministic chaos fault-injection simulator for resilience testing."""

from __future__ import annotations

import random


class FaultInjector:
    """Injects deterministic transient errors at a configured failure rate."""

    def __init__(self, failure_rate: float = 0.0, seed: int = 42) -> None:
        if not (0.0 <= failure_rate <= 1.0):
            raise ValueError("failure_rate must be in [0.0, 1.0]")
        self.failure_rate = failure_rate
        self._rng = random.Random(seed)
        self.injected_count = 0

    def maybe_fail(self, label: str = "injected_fault") -> None:
        """Raise RuntimeError with probability *failure_rate*."""
        if self._rng.random() < self.failure_rate:
            self.injected_count += 1
            raise RuntimeError(label)
