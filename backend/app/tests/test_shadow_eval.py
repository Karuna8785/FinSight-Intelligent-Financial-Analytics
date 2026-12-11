"""Tests for champion vs challenger shadow evaluation."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.shadow_eval import evaluate_shadow_challenger  # noqa: E402


def test_shadow_challenger_promotion_gate() -> None:
    champ = [0.1, 0.2, 0.8, 0.9, 0.3]
    good_shadow = [0.12, 0.22, 0.78, 0.88, 0.28]
    res_ok = evaluate_shadow_challenger(champ, good_shadow)
    assert res_ok["eligible_for_promotion"] is True
    assert res_ok["agreement_rate"] == 1.0

    bad_shadow = [0.9, 0.8, 0.1, 0.2, 0.9]
    res_bad = evaluate_shadow_challenger(champ, bad_shadow)
    assert res_bad["eligible_for_promotion"] is False
