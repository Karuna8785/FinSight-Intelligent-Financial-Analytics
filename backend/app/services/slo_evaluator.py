"""Endpoint SLO latency percentile and error-budget evaluator."""

from __future__ import annotations

import math
from typing import Any


def _percentile(sorted_vals: list[float], pct: float) -> float:
    idx = min(len(sorted_vals) - 1, max(0, math.ceil((pct / 100.0) * len(sorted_vals)) - 1))
    return round(sorted_vals[idx], 3)


def evaluate_slo(
    latencies_ms: list[float],
    error_count: int,
    p95_target_ms: float = 200.0,
    max_error_rate_pct: float = 1.0,
) -> dict[str, Any]:
    """Evaluate p50/p95/p99 latency and error rate against SLO targets."""
    if not latencies_ms:
        raise ValueError("latencies_ms must be non-empty")
    ordered = sorted(latencies_ms)
    total = len(ordered)
    p50 = _percentile(ordered, 50.0)
    p95 = _percentile(ordered, 95.0)
    p99 = _percentile(ordered, 99.0)
    err_rate = round((error_count / total) * 100.0, 4)
    return {
        "p50_ms": p50,
        "p95_ms": p95,
        "p99_ms": p99,
        "error_rate_pct": err_rate,
        "slo_met": p95 <= p95_target_ms and err_rate <= max_error_rate_pct,
    }
