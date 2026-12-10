"""Tests for health/readiness probes, Prometheus metrics, cursor pagination, and streaming exports."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_health_probes_and_prometheus_metrics(client: TestClient) -> None:
    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "live"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["checks"]["database"] == "ok"

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "finsight_transactions_total" in metrics.text
    assert "finsight_transaction_volume_usd_total" in metrics.text


def test_cursor_pagination_traverses_without_duplicates(client: TestClient) -> None:
    headers = auth_headers(client, "analyst@finsight.local", "FinSightAnalyst!2026")
    seen_ids: list[int] = []
    cursor = None

    for _ in range(5):
        params = {"limit": 5}
        if cursor is not None:
            params["cursor_id"] = cursor
        resp = client.get("/api/v1/transactions/cursor", headers=headers, params=params)
        assert resp.status_code == 200
        body = resp.json()
        page_ids = [item["id"] for item in body["items"]]
        assert page_ids == sorted(page_ids, reverse=True)
        seen_ids.extend(page_ids)
        if not body["has_more"]:
            break
        cursor = body["next_cursor"]

    assert len(seen_ids) == len(set(seen_ids))
    assert len(seen_ids) > 5


def test_streaming_csv_and_jsonl_exports(client: TestClient) -> None:
    headers = auth_headers(client, "auditor@finsight.local", "FinSightAuditor!2026")

    csv_resp = client.get("/api/v1/transactions/export?export_format=csv", headers=headers)
    assert csv_resp.status_code == 200
    lines = [line for line in csv_resp.text.splitlines() if line.strip()]
    assert lines[0].startswith("id,transaction_ref,customer_id")
    assert len(lines) > 2

    jsonl_resp = client.get("/api/v1/transactions/export?export_format=jsonl", headers=headers)
    assert jsonl_resp.status_code == 200
    records = [json.loads(line) for line in jsonl_resp.text.splitlines() if line.strip()]
    assert len(records) == len(lines) - 1
    assert "transaction_ref" in records[0]
