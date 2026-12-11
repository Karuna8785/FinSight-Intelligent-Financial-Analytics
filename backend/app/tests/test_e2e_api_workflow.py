"""End-to-end FastAPI workflow smoke test across auth, transactions, and alerts."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_e2e_auth_transactions_dashboard_and_alerts_flow(client: TestClient) -> None:
    health = client.get("/health")
    assert health.status_code == 200

    headers = auth_headers(client, "admin@finsight.local", "FinSightAdmin!2026")

    tx_resp = client.get("/api/v1/transactions?page_size=10", headers=headers)
    assert tx_resp.status_code == 200
    assert len(tx_resp.json()["items"]) == 10

    dash_resp = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash_resp.status_code == 200

    alerts_resp = client.get("/api/v1/alerts", headers=headers)
    assert alerts_resp.status_code == 200
