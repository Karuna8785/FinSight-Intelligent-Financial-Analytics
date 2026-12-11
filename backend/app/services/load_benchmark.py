"""Lightweight service throughput and p95 latency benchmark runner."""

from __future__ import annotations

from collections.abc import Callable
import math
import time
from typing import Any


def run_throughput_benchmark(
    fn: Callable[[], Any],
    iterations: int = 200,
    p95_budget_ms: float = 50.0,
) -> dict[str, Any]:
    """Run *fn* for *iterations* and report throughput and p95 latency."""
    if iterations < 1:
        raise ValueError("iterations must be >= 1")
    latencies_ms: list[float] = []
    started = time.perf_counter()
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)
    total_sec = max(time.perf_counter() - started, 1e-6)
    latencies_ms.sort()
    p95_idx = min(len(latencies_ms) - 1, max(0, math.ceil(0.95 * len(latencies_ms)) - 1))
    p95_ms = round(latencies_ms[p95_idx], 4)
    return {
        "iterations": iterations,
        "ops_per_sec": round(iterations / total_sec, 2),
        "p95_ms": p95_ms,
        "within_budget": p95_ms <= p95_budget_ms,
    }
