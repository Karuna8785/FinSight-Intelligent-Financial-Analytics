"""Tests for institutional API keys, X-API-Key authentication, and permission scopes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_api_key_lifecycle_and_scope_enforcement(client: TestClient) -> None:
    admin_headers = auth_headers(client, "admin@finsight.local", "FinSightAdmin!2026")

    # Viewer should not be allowed to issue API keys
    viewer_headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")
    denied_resp = client.post(
        "/api/v1/api-keys",
        headers=viewer_headers,
        json={"name": "Unauthorized Key", "scopes": ["transactions:read"]},
    )
    assert denied_resp.status_code == 403

    # Admin creates a scoped key without api_keys:manage
    create_resp = client.post(
        "/api/v1/api-keys",
        headers=admin_headers,
        json={
            "name": "Payment Gateway Ingestor",
            "scopes": ["transactions:read", "transactions:write"],
            "expires_in_days": 30,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    raw_key = created["raw_api_key"]
    assert raw_key.startswith("fs_live_")
    assert created["key_prefix"] == raw_key[:16]

    api_key_headers = {"X-API-Key": raw_key}

    # Key can read transactions and permission catalog
    tx_list = client.get("/api/v1/transactions?page_size=5", headers=api_key_headers)
    assert tx_list.status_code == 200

    catalog = client.get("/api/v1/api-keys/permissions/catalog", headers=api_key_headers)
    assert catalog.status_code == 200
    assert set(catalog.json()["effective_scopes"]) == {
        "transactions:read",
        "transactions:write",
    }

    # Key lacks api_keys:manage scope so creating another key via this key fails with 403
    escalate = client.post(
        "/api/v1/api-keys",
        headers=api_key_headers,
        json={"name": "Escalated Key", "scopes": ["*"]},
    )
    assert escalate.status_code == 403

    # Admin revokes the key -> subsequent X-API-Key requests fail with 401
    revoke_resp = client.delete(f"/api/v1/api-keys/{created['id']}", headers=admin_headers)
    assert revoke_resp.status_code == 200
    assert revoke_resp.json()["is_active"] is False

    after_revoke = client.get("/api/v1/transactions", headers=api_key_headers)
    assert after_revoke.status_code == 401
