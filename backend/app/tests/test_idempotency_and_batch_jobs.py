"""Tests for Idempotency-Key transaction replay protection and batch CSV ingestion jobs."""

from __future__ import annotations

import io

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_transaction_idempotency_key_replay_and_conflict(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")
    payload = {
        "customer_id": 1,
        "merchant_name": "Idempotent Merchant",
        "merchant_category": "saas",
        "channel": "card",
        "country": "US",
        "original_amount": 325.0,
        "original_currency": "USD",
        "direction": "outflow",
    }

    first = client.post(
        "/api/v1/transactions",
        headers={**headers, "Idempotency-Key": "idem-tx-001"},
        json=payload,
    )
    assert first.status_code == 201
    first_body = first.json()

    # Exact retry with same Idempotency-Key returns same transaction without duplicating
    replay = client.post(
        "/api/v1/transactions",
        headers={**headers, "Idempotency-Key": "idem-tx-001"},
        json=payload,
    )
    assert replay.status_code == 201
    assert replay.json()["id"] == first_body["id"]
    assert replay.json()["transaction_ref"] == first_body["transaction_ref"]

    # Different payload with same Idempotency-Key raises 409 Conflict
    conflict = client.post(
        "/api/v1/transactions",
        headers={**headers, "Idempotency-Key": "idem-tx-001"},
        json={**payload, "original_amount": 999.0},
    )
    assert conflict.status_code == 409


def test_batch_csv_ingestion_job_queues_and_completes(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")
    csv_content = (
        "customer_id,merchant_name,merchant_category,channel,country,original_amount,original_currency,direction\n"
        "1,CloudScale,saas,card,US,210.00,USD,outflow\n"
        "1,WireHub,wire_transfer,wire,GB,4500.00,GBP,outflow\n"
    )
    files = {"file": ("batch_sample.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}

    resp = client.post("/api/v1/transactions/batch-jobs", headers=headers, files=files)
    assert resp.status_code == 202
    job = resp.json()
    assert job["job_code"].startswith("JOB-")
    assert job["total_rows"] == 2

    # FastAPI TestClient executes BackgroundTasks before returning, so job is completed
    detail = client.get(f"/api/v1/transactions/batch-jobs/{job['job_code']}", headers=headers)
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["status"] == "completed"
    assert detail_body["imported_count"] == 2
    assert detail_body["failed_count"] == 0

    listing = client.get("/api/v1/transactions/batch-jobs", headers=headers)
    assert listing.status_code == 200
    assert any(item["job_code"] == job["job_code"] for item in listing.json())
