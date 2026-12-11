"""Tests for throughput and p95 latency benchmark runner."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.load_benchmark import run_throughput_benchmark  # noqa: E402


def test_run_throughput_benchmark_reports_p95_and_ops() -> None:
    res = run_throughput_benchmark(lambda: sum(range(50)), iterations=100, p95_budget_ms=50.0)
    assert res["iterations"] == 100
    assert res["ops_per_sec"] > 0
    assert res["within_budget"] is True
