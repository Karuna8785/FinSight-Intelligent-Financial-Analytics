"""Tests for data quality pipeline, ledger invariant checks, and PII masking."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.pii import mask_email, mask_identifier, mask_phone, pseudonymize_identifier
from app.tests.conftest import auth_headers


def test_pii_masking_and_pseudonymization() -> None:
    assert mask_email("alice.morgan@finsight.io") == "a**********n@finsight.io"
    assert mask_phone("+1 (415) 555-8291") == "*******8291"
    assert mask_identifier("ACCT-987654", visible_tail=4) == "*******7654"
    p1 = pseudonymize_identifier("Alice@FinSight.io", salt="test-salt")
    p2 = pseudonymize_identifier("alice@finsight.io", salt="test-salt")
    assert p1.startswith("psn_")
    assert p1 == p2


def test_data_quality_and_ledger_invariant_endpoints(client: TestClient) -> None:
    headers = auth_headers(client, "auditor@finsight.local", "FinSightAuditor!2026")

    dq = client.get("/api/v1/data-quality/report", headers=headers)
    assert dq.status_code == 200
    dq_body = dq.json()
    assert dq_body["overall_status"] == "healthy"
    assert dq_body["total_transactions_scanned"] > 0

    inv = client.get("/api/v1/data-quality/ledger-invariants", headers=headers)
    assert inv.status_code == 200
    assert inv.json()["invariant_status"] == "valid"
    assert inv.json()["fx_conversion_imbalances"] == 0

    masked = client.get("/api/v1/data-quality/customers/1/masked", headers=headers)
    assert masked.status_code == 200
    masked_body = masked.json()
    assert "*" in masked_body["email"]
    assert masked_body["email_pseudonym"].startswith("psn_")
