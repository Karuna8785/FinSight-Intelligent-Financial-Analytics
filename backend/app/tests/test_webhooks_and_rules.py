"""Tests for HMAC-signed webhooks and configurable versioned fraud rules."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.services.webhook_service import verify_webhook_signature
from app.tests.conftest import auth_headers


def test_webhook_subscription_signing_and_dispatch(client: TestClient) -> None:
    admin_headers = auth_headers(client, "admin@finsight.local", "FinSightAdmin!2026")

    sub_resp = client.post(
        "/api/v1/webhooks",
        headers=admin_headers,
        json={
            "name": "SIEM Fraud Sink",
            "target_url": "https://siem.example.internal/hooks/finsight",
            "event_types": ["transaction.flagged", "alert.created"],
        },
    )
    assert sub_resp.status_code == 201
    sub = sub_resp.json()
    secret = sub["secret"]
    assert secret.startswith("whsec_")

    dispatch_resp = client.post(
        f"/api/v1/webhooks/{sub['id']}/dispatch",
        headers=admin_headers,
        json={
            "event_type": "transaction.flagged",
            "payload": {"transaction_ref": "TXN-TEST-99", "score": 89.5},
            "deliver_live": False,
        },
    )
    assert dispatch_resp.status_code == 200
    delivery = dispatch_resp.json()
    assert delivery["delivery_status"] == "simulated"

    canonical_bytes = json.dumps(
        delivery["payload_json"], sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    assert verify_webhook_signature(secret, delivery["signature_header"], canonical_bytes) is True
    assert verify_webhook_signature("wrong-secret", delivery["signature_header"], canonical_bytes) is False

    history = client.get(f"/api/v1/webhooks/{sub['id']}/deliveries", headers=admin_headers)
    assert history.status_code == 200
    assert len(history.json()) == 1


def test_fraud_rule_versioning_and_dry_run_simulation(client: TestClient) -> None:
    admin_headers = auth_headers(client, "admin@finsight.local", "FinSightAdmin!2026")

    r1 = client.post(
        "/api/v1/rules",
        headers=admin_headers,
        json={
            "rule_code": "HIGH_VALUE_WIRE",
            "name": "High Value Wire Threshold",
            "rule_type": "amount_threshold",
            "threshold_value": 5000.0,
            "weight_points": 45.0,
        },
    )
    assert r1.status_code == 201
    rule = r1.json()
    assert rule["version"] == 1

    r2 = client.post(
        "/api/v1/rules",
        headers=admin_headers,
        json={
            "rule_code": "CROSS_BORDER_MISMATCH",
            "name": "Cross Border Country Mismatch",
            "rule_type": "geo_mismatch",
            "threshold_value": 0.0,
            "weight_points": 35.0,
        },
    )
    assert r2.status_code == 201

    patched = client.patch(
        f"/api/v1/rules/{rule['id']}",
        headers=admin_headers,
        json={"threshold_value": 4000.0, "change_reason": "Tighten wire threshold"},
    )
    assert patched.status_code == 200
    assert patched.json()["version"] == 2

    versions = client.get(f"/api/v1/rules/{rule['id']}/versions", headers=admin_headers)
    assert versions.status_code == 200
    assert len(versions.json()) == 2
    assert versions.json()[0]["version"] == 2

    sim = client.post(
        "/api/v1/rules/simulate",
        headers=admin_headers,
        json={
            "amount_usd": 4500.0,
            "tx_count_24h": 2,
            "country": "GB",
            "customer_country": "US",
            "channel": "wire",
            "hour_of_day": 14,
        },
    )
    assert sim.status_code == 200
    sim_body = sim.json()
    assert sim_body["total_rule_score"] == 80.0
    assert sim_body["risk_level"] == "critical"
    assert len(sim_body["matched_rules"]) == 2
