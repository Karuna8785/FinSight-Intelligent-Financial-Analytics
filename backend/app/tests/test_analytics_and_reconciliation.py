"""Tests for dashboard KPIs, expense anomalies, cash flow forecasting, and payment reconciliation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_dashboard_overview_metrics_from_db(client: TestClient) -> None:
    headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")
    resp = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total_transactions"] == 180
    assert data["total_value_usd"] > 0
    assert data["suspicious_transactions"] >= 12
    assert data["total_revenue_usd"] > 0
    assert len(data["monthly_performance"]) >= 4
    assert len(data["channel_breakdown"]) >= 4


def test_expense_patterns_and_unusual_spending_detection(client: TestClient) -> None:
    headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")
    resp = client.get("/api/v1/analytics/expenses", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total_expense_usd"] > 0
    assert len(data["by_category"]) >= 4
    assert len(data["top_merchants"]) >= 4
    assert len(data["customer_spending"]) == 10
    assert len(data["unusual_patterns"]) >= 1


def test_cashflow_forecast_separates_actuals_and_predictions(client: TestClient) -> None:
    headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")
    resp = client.get("/api/v1/analytics/forecast?horizon_months=3", headers=headers)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["horizon_months"] == 3
    actuals = [p for p in data["series"] if not p["is_forecast"]]
    forecasts = [p for p in data["series"] if p["is_forecast"]]
    assert len(actuals) >= 4
    assert len(forecasts) == 3
    assert all(p["inflow_lower_usd"] is not None and p["inflow_upper_usd"] is not None for p in forecasts)


def test_payment_reconciliation_detects_matched_unmatched_duplicate_and_mismatch(
    client: TestClient,
) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")
    resp = client.post("/api/v1/reconciliation/run", headers=headers)
    assert resp.status_code == 200, resp.text
    recon = resp.json()
    assert recon["matched_count"] >= 90
    assert recon["unmatched_transaction_count"] >= 1
    assert recon["unmatched_payment_count"] >= 1
    assert recon["duplicate_count"] >= 1
    assert recon["amount_mismatch_count"] >= 1
    assert recon["total_discrepancy_usd"] > 0
