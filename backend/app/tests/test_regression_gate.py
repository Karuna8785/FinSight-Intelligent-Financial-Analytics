"""Tests for model and API regression baseline gate."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.regression_gate import check_regression_gate  # noqa: E402


def test_regression_gate_blocks_metric_drop() -> None:
    base = {"roc_auc": 0.95, "pr_auc": 0.88}
    ok = check_regression_gate(base, {"roc_auc": 0.945, "pr_auc": 0.875}, max_drop_pct=2.0)
    assert ok["passed"] is True

    bad = check_regression_gate(base, {"roc_auc": 0.80, "pr_auc": 0.88}, max_drop_pct=2.0)
    assert bad["passed"] is False
    assert bad["regressions"][0]["metric"] == "roc_auc"
