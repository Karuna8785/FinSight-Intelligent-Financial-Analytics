"""Tests for customer profiles, transaction engine, CSV import, simulated FX, and risk scoring."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_customer_crud_and_summary(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    created = client.post(
        "/api/v1/customers",
        json={
            "full_name": "Kiran Patel",
            "email": "kiran.patel@example.com",
            "phone": "+1-512-555-0199",
            "country": "US",
            "segment": "corporate",
            "risk_tier": "low",
            "account_balance_usd": 120000.0,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    cid = created.json()["id"]

    summary = client.get("/api/v1/customers/1", headers=headers)
    assert summary.status_code == 200
    body = summary.json()
    assert body["total_transactions"] >= 1
    assert "spending_by_category" in body

    updated = client.patch(
        f"/api/v1/customers/{cid}",
        json={"risk_tier": "medium", "kyc_status": "verified"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["risk_tier"] == "medium"


def test_transaction_creation_simulated_fx_and_auto_risk_alert(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    # High-value cross-border crypto transaction triggers high/critical risk score
    resp = client.post(
        "/api/v1/transactions",
        json={
            "customer_id": 1,
            "merchant_name": "Offshore Crypto Bridge",
            "merchant_category": "crypto_exchange",
            "channel": "crypto",
            "country": "NG",
            "original_amount": 30000.0,
            "original_currency": "EUR",
            "direction": "outflow",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    tx = resp.json()
    assert tx["is_simulated_rate"] is True
    assert tx["simulated_fx_rate"] == 1.08
    assert tx["amount_usd"] == 32400.0
    assert tx["is_suspicious"] is True
    assert tx["risk_score"]["risk_level"] in {"high", "critical"}
    assert len(tx["risk_score"]["indicators_json"]) >= 3


def test_csv_import_validation_and_filtering(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    csv_content = (
        "customer_id,merchant_name,merchant_category,channel,country,original_amount,original_currency,direction\n"
        "1,CloudScale AWS,saas,card,US,250.50,USD,outflow\n"
        "2,London Travel,travel,card,GB,400.00,GBP,outflow\n"
        "99999,Invalid Customer,saas,card,US,100.00,USD,outflow\n"
    )
    resp = client.post(
        "/api/v1/transactions/import-csv",
        files={"file": ("batch.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    result = resp.json()
    assert result["total_rows"] == 3
    assert result["imported_count"] == 2
    assert result["failed_count"] == 1

    filtered = client.get(
        "/api/v1/transactions?search=CloudScale&currency=USD&sort_by=amount_usd&sort_dir=asc",
        headers=headers,
    )
    assert filtered.status_code == 200
    assert filtered.json()["meta"]["total"] >= 1


def test_multi_currency_and_risk_distribution_endpoints(client: TestClient) -> None:
    headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")

    mc = client.get("/api/v1/transactions/multi-currency-analytics", headers=headers)
    assert mc.status_code == 200
    assert "simulated" in mc.json()["disclaimer"].lower()
    assert len(mc.json()["currencies"]) >= 4

    dist = client.get("/api/v1/risk/distribution", headers=headers)
    assert dist.status_code == 200
    assert dist.json()["total_scored"] >= 180

    susp = client.get("/api/v1/risk/suspicious?min_score=65", headers=headers)
    assert susp.status_code == 200
    assert susp.json()["meta"]["total"] >= 12
