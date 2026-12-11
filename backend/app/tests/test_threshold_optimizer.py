"""Tests for cost-sensitive fraud decision threshold optimizer."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.threshold_optimizer import find_optimal_fraud_threshold  # noqa: E402


def test_find_optimal_fraud_threshold_lowers_threshold_when_fn_costly() -> None:
    y_true = [0, 0, 0, 0, 1, 1, 1]
    y_prob = [0.05, 0.10, 0.15, 0.20, 0.35, 0.40, 0.80]
    res = find_optimal_fraud_threshold(
        y_true, y_prob, false_positive_cost=10.0, false_negative_cost=500.0
    )
    assert res["optimal_threshold"] <= 0.35
    assert res["false_negatives"] == 0
    assert res["min_total_cost"] == 0.0
