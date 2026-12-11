"""Tests for SLO latency percentile and error-budget evaluator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.slo_evaluator import evaluate_slo  # noqa: E402


def test_evaluate_slo_pass_and_breach() -> None:
    ok = evaluate_slo([10.0, 20.0, 30.0, 40.0, 50.0], error_count=0, p95_target_ms=100.0)
    assert ok["slo_met"] is True
    assert ok["p50_ms"] == 30.0

    breach = evaluate_slo([10.0, 20.0, 300.0], error_count=1, p95_target_ms=100.0)
    assert breach["slo_met"] is False
