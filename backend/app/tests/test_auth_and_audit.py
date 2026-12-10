"""Authentication, RBAC, profile, and audit trail API tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_login_and_profile_update(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.analyst@example.com",
            "username": "newanalyst",
            "full_name": "New Analyst",
            "password": "StrongPassword!123",
            "department": "Risk Desk",
        },
    )
    assert reg.status_code == 201, reg.text
    assert reg.json()["role_name"] == "viewer"

    headers = auth_headers(client, "new.analyst@example.com", "StrongPassword!123")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["username"] == "newanalyst"

    updated = client.patch(
        "/api/v1/auth/me",
        json={"full_name": "Senior New Analyst", "department": "Financial Crime"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Senior New Analyst"
    assert updated.json()["department"] == "Financial Crime"


def test_invalid_login_rejected_and_audited(client: TestClient) -> None:
    bad = client.post(
        "/api/v1/auth/login",
        json={"identifier": "admin@finsight.local", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    auditor_headers = auth_headers(client, "auditor@finsight.local", "FinSightAuditor!2026")
    logs = client.get("/api/v1/audit-logs?action=LOGIN_FAILED", headers=auditor_headers)
    assert logs.status_code == 200
    assert logs.json()["meta"]["total"] >= 1


def test_rbac_enforcement_on_admin_and_audit_routes(client: TestClient) -> None:
    viewer_headers = auth_headers(client, "viewer@finsight.local", "FinSightViewer!2026")
    admin_headers = auth_headers(client, "admin@finsight.local", "FinSightAdmin!2026")

    # Viewer cannot inspect audit logs or list all users
    assert client.get("/api/v1/audit-logs", headers=viewer_headers).status_code == 403
    assert client.get("/api/v1/auth/users", headers=viewer_headers).status_code == 403

    # Admin can inspect audit logs and promote a user role
    summary = client.get("/api/v1/audit-logs/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["total_events"] >= 1

    users = client.get("/api/v1/auth/users", headers=admin_headers)
    assert users.status_code == 200
    viewer_user = next(u for u in users.json() if u["username"] == "viewer")

    promoted = client.patch(
        f"/api/v1/auth/users/{viewer_user['id']}/role",
        json={"role_name": "analyst", "is_active": True},
        headers=admin_headers,
    )
    assert promoted.status_code == 200
    assert promoted.json()["role_name"] == "analyst"
