"""Tests for Precision-Recall curve and F-beta summary helper."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.pr_curve_metrics import compute_pr_summary  # noqa: E402


def test_compute_pr_summary_returns_auc_and_f2() -> None:
    y_true = [0, 0, 0, 1, 1, 1]
    y_prob = [0.05, 0.15, 0.25, 0.70, 0.85, 0.95]
    summary = compute_pr_summary(y_true, y_prob, threshold=0.5, beta=2.0)
    assert summary["pr_auc"] == 1.0
    assert summary["f_beta"] == 1.0
    assert summary["point_count"] >= 2  # type: ignore[operator]
