"""Tests for synthetic data generation, ML fraud training, evaluation, and FastAPI inference."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.tests.conftest import auth_headers  # noqa: E402
from ml.training.generate_data import generate_synthetic_transactions  # noqa: E402


def test_synthetic_data_generator_produces_valid_schema() -> None:
    df = generate_synthetic_transactions(n_samples=300, seed=7)
    assert len(df) == 300
    assert {"amount_usd", "channel", "merchant_category", "country", "is_fraud"}.issubset(
        set(df.columns)
    )
    assert set(df["is_fraud"].unique()).issubset({0, 1})
    assert df["is_fraud"].sum() > 0


def test_ml_model_metrics_and_adhoc_prediction(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    metrics = client.get("/api/v1/fraud/model-metrics", headers=headers)
    assert metrics.status_code == 200, metrics.text
    m = metrics.json()
    assert m["is_synthetic_data"] is True
    assert "synthetic" in m["disclaimer"].lower()
    assert len(m["confusion_matrix"]) == 2
    assert len(m["comparison"]) == 2
    assert 0.0 <= m["roc_auc"] <= 1.0

    # High-risk scenario vs low-risk scenario
    high_risk = client.post(
        "/api/v1/fraud/predict-adhoc",
        json={
            "amount_usd": 28000.0,
            "customer_avg_amount_usd": 400.0,
            "hour_of_day": 2,
            "channel": "crypto",
            "merchant_category": "crypto_exchange",
            "country": "NG",
            "customer_country": "US",
            "customer_risk_tier": "high",
            "customer_tx_velocity_24h": 7,
            "original_currency": "EUR",
        },
        headers=headers,
    )
    assert high_risk.status_code == 200, high_risk.text
    low_risk = client.post(
        "/api/v1/fraud/predict-adhoc",
        json={
            "amount_usd": 120.0,
            "customer_avg_amount_usd": 250.0,
            "hour_of_day": 14,
            "channel": "card",
            "merchant_category": "saas",
            "country": "US",
            "customer_country": "US",
            "customer_risk_tier": "low",
            "customer_tx_velocity_24h": 1,
            "original_currency": "USD",
        },
        headers=headers,
    )
    assert low_risk.status_code == 200, low_risk.text
    assert high_risk.json()["fraud_probability"] > low_risk.json()["fraud_probability"]
    assert len(high_risk.json()["top_drivers"]) >= 1


def test_ml_score_persisted_transaction_and_list_predictions(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    pred = client.post("/api/v1/fraud/predict/14?threshold=0.45", headers=headers)
    assert pred.status_code == 200, pred.text
    body = pred.json()
    assert body["transaction_id"] == 14
    assert 0.0 <= body["fraud_probability"] <= 1.0

    listing = client.get("/api/v1/fraud/predictions", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) >= 1
