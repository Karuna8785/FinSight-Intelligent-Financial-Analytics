"""Tests for budget variance analyzer."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.budget_variance import analyze_budget_variance  # noqa: E402


def test_analyze_budget_variance_flags_overspend() -> None:
    report = analyze_budget_variance(
        budgets_usd={"cloud": 1000.0, "travel": 500.0},
        actuals_usd={"cloud": 1250.0, "travel": 480.0},
        alert_threshold_pct=10.0,
    )
    assert report["overspend_categories"] == ["cloud"]
    assert report["total_budget_usd"] == 1500.0
    assert report["total_actual_usd"] == 1730.0
