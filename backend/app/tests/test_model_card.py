"""Tests for ML model card generator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.model_card import generate_model_card  # noqa: E402


def test_generate_model_card_renders_metrics_and_features() -> None:
    card = generate_model_card(
        model_name="FinSight-XGB-Fraud",
        version="v2.1.0",
        metrics={"roc_auc": 0.962, "pr_auc": 0.884},
        features=["amount_usd", "tx_count_1h", "country_risk"],
    )
    assert card["feature_count"] == 3
    assert "# Model Card: FinSight-XGB-Fraud (v2.1.0)" in card["markdown"]
    assert "**roc_auc**: 0.962" in card["markdown"]
    assert "`tx_count_1h`" in card["markdown"]
