"""Tests for deterministic feature flag evaluator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.feature_flags import evaluate_feature_flag  # noqa: E402


def test_feature_flag_override_and_rollout_bounds() -> None:
    assert evaluate_feature_flag("new_ui", "user-1", rollout_pct=0.0) is False
    assert evaluate_feature_flag("new_ui", "user-1", rollout_pct=100.0) is True
    assert (
        evaluate_feature_flag("new_ui", "vip-1", rollout_pct=0.0, enabled_subjects={"vip-1"})
        is True
    )
    first = evaluate_feature_flag("new_ui", "user-42", rollout_pct=50.0)
    second = evaluate_feature_flag("new_ui", "user-42", rollout_pct=50.0)
    assert first == second
