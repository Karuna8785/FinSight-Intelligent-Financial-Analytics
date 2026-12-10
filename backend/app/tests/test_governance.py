"""Tests for fraud investigations, real-time alerts, and report generation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_investigation_lifecycle_and_notes(client: TestClient) -> None:
    analyst_headers = auth_headers(
        client,
        "analyst@finsight.local",
        "FinSightAnalyst!2026",
    )

    created = client.post(
        "/api/v1/investigations",
        headers=analyst_headers,
        json={
            "transaction_id": 14,
            "customer_id": 4,
            "title": "Review suspicious cross-border payment",
            "priority": "critical",
            "evidence_refs": ["risk-score:TXN-00014", "log:TXN-00014"],
        },
    )
    assert created.status_code == 200, created.text
    case = created.json()
    assert case["status"] == "open"
    assert case["case_number"].startswith("CASE-")

    note = client.post(
        f"/api/v1/investigations/{case['id']}/notes",
        headers=analyst_headers,
        json={
            "note_text": "Merchant statement and simulated FX record attached.",
            "evidence_ref": "document:statement-14",
        },
    )
    assert note.status_code == 200, note.text

    updated = client.patch(
        f"/api/v1/investigations/{case['id']}",
        headers=analyst_headers,
        json={"status": "resolved", "resolution_summary": "No policy breach confirmed in simulation."},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "resolved"
    assert updated.json()["resolved_at"] is not None


def test_alert_creation_acknowledgement_and_rbac(client: TestClient) -> None:
    analyst_headers = auth_headers(
        client,
        "analyst@finsight.local",
        "FinSightAnalyst!2026",
    )
    viewer_headers = auth_headers(
        client,
        "viewer@finsight.local",
        "FinSightViewer!2026",
    )

    created = client.post(
        "/api/v1/alerts",
        headers=analyst_headers,
        json={
            "transaction_id": 14,
            "severity": "critical",
            "title": "Cross-border velocity alert",
            "message": "Manual review alert created for a suspicious payment.",
        },
    )
    assert created.status_code == 200, created.text
    alert_id = created.json()["id"]

    acknowledged = client.patch(
        f"/api/v1/alerts/{alert_id}",
        headers=analyst_headers,
        json={"status": "acknowledged"},
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["status"] == "acknowledged"

    assert client.get("/api/v1/alerts", headers=viewer_headers).status_code == 200
    denied = client.post(
        "/api/v1/alerts",
        headers=viewer_headers,
        json={
            "transaction_id": 14,
            "severity": "high",
            "title": "Unauthorized alert",
            "message": "This request must be rejected.",
        },
    )
    assert denied.status_code == 403


def test_suspicious_transaction_csv_report(client: TestClient) -> None:
    auditor_headers = auth_headers(
        client,
        "auditor@finsight.local",
        "FinSightAuditor!2026",
    )

    response = client.post(
        "/api/v1/reports/suspicious-transactions/csv",
        headers=auditor_headers,
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/csv")
    assert "transaction_ref" in response.text
    assert "TXN-" in response.text

    reports = client.get("/api/v1/reports", headers=auditor_headers)
    assert reports.status_code == 200
    assert any(r["report_type"] == "suspicious_transactions" for r in reports.json())


def test_alert_websocket_stream(client: TestClient) -> None:
    with client.websocket_connect("/api/v1/ws/alerts") as websocket:
        message = websocket.receive_json()
        assert message["type"] == "connected"
