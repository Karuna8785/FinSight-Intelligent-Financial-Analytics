"""Tests for PSI drift monitoring, Isolation Forest anomalies, K-Means segmentation, and threshold optimization."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.ml.intelligence import compute_psi, optimize_cost_threshold
from app.tests.conftest import auth_headers


def test_psi_drift_and_cost_threshold_math() -> None:
    stable = compute_psi([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], [12, 22, 31, 42, 48, 62, 71, 82, 91, 99])
    assert stable["status"] == "stable"
    assert stable["psi"] < 0.10

    drifted = compute_psi([10, 12, 14, 15, 16, 18, 20, 22, 24, 25], [800, 850, 900, 950, 1000, 1100, 1200, 1300, 1400, 1500])
    assert drifted["status"] == "significant_drift"
    assert drifted["psi"] >= 0.25

    opt = optimize_cost_threshold(
        [0, 0, 0, 0, 1, 1, 1, 1],
        [0.05, 0.12, 0.18, 0.24, 0.35, 0.65, 0.85, 0.92],
        false_positive_cost=10.0,
        false_negative_cost=500.0,
    )
    assert 0.1 <= opt["optimal_threshold"] <= 0.9
    assert opt["min_total_cost"] <= opt["baseline_cost_at_0_5"]


def test_ml_intelligence_endpoints(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    drift = client.get("/api/v1/fraud/drift-monitor", headers=headers)
    assert drift.status_code == 200
    assert "amount_usd" in drift.json()["features"]

    anomalies = client.get("/api/v1/fraud/anomalies", headers=headers)
    assert anomalies.status_code == 200
    assert anomalies.json()["algorithm"] == "IsolationForest"
    assert anomalies.json()["total_evaluated"] > 0

    segments = client.get("/api/v1/fraud/customer-segments?n_clusters=3", headers=headers)
    assert segments.status_code == 200
    assert segments.json()["algorithm"] == "KMeans"
    assert segments.json()["customer_count"] > 0

    opt = client.post("/api/v1/fraud/threshold-optimizer", headers=headers)
    assert opt.status_code == 200
    assert "optimal_threshold" in opt.json()
