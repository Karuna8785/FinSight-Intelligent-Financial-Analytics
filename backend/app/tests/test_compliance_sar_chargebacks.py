"""Tests for tamper-evident audit hash chain, SAR dossier exports, and chargebacks."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_audit_hash_chain_verification_and_sar_export(client: TestClient) -> None:
    analyst_headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")
    auditor_headers = auth_headers(client, "auditor@finsight.local", "FinSightAuditor!2026")

    # Open an investigation so SAR export has a real case
    case_resp = client.post(
        "/api/v1/investigations",
        headers=analyst_headers,
        json={
            "transaction_id": 1,
            "customer_id": 1,
            "title": "SAR Test Escalated Wire Case",
            "priority": "critical",
        },
    )
    assert case_resp.status_code == 200
    case_id = case_resp.json()["id"]

    sar = client.get(f"/api/v1/compliance/sar/{case_id}?mask_pii=true", headers=auditor_headers)
    assert sar.status_code == 200
    sar_body = sar.json()
    assert sar_body["sar_schema_version"] == "FinSight-SAR-1.0"
    assert "*" in sar_body["subject"]["email"]

    chain = client.get("/api/v1/compliance/audit-chain/verify", headers=auditor_headers)
    assert chain.status_code == 200
    assert chain.json()["intact"] is True
    assert chain.json()["checked_links"] >= 2


def test_chargeback_lifecycle_and_recovery_analytics(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")

    opened = client.post(
        "/api/v1/compliance/chargebacks",
        headers=headers,
        json={
            "transaction_id": 1,
            "reason_code": "unauthorized_card",
            "disputed_amount_usd": 1000.0,
            "notes": "Cardholder dispute received via gateway",
        },
    )
    assert opened.status_code == 201
    cb = opened.json()
    assert cb["chargeback_code"].startswith("CB-")
    assert cb["status"] == "opened"

    won = client.patch(
        f"/api/v1/compliance/chargebacks/{cb['id']}",
        headers=headers,
        json={"status": "won", "recovered_amount_usd": 750.0, "notes": "Representment accepted"},
    )
    assert won.status_code == 200
    assert won.json()["recovered_amount_usd"] == 750.0

    analytics = client.get("/api/v1/compliance/chargebacks/analytics", headers=headers)
    assert analytics.status_code == 200
    body = analytics.json()
    assert body["total_cases"] >= 1
    assert body["total_recovered_usd"] >= 750.0
    assert body["recovery_rate_pct"] > 0.0
