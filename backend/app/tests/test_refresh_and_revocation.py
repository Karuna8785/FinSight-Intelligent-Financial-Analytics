"""Tests for refresh token rotation, reuse detection, and JWT revocation on logout."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_login_issues_refresh_token_and_rotates_cleanly(client: TestClient) -> None:
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "analyst@finsight.local", "password": "FinSightAnalyst!2026"},
    )
    assert login_resp.status_code == 200
    body = login_resp.json()
    assert body["access_token"]
    assert body["refresh_token"]

    sessions_resp = client.get(
        "/api/v1/auth/sessions",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert sessions_resp.status_code == 200
    assert len(sessions_resp.json()) >= 1

    refresh_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": body["refresh_token"]},
    )
    assert refresh_resp.status_code == 200
    rotated = refresh_resp.json()
    assert rotated["access_token"] != body["access_token"]
    assert rotated["refresh_token"] != body["refresh_token"]

    # Reusing the old refresh token must fail and revoke the family
    reuse_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": body["refresh_token"]},
    )
    assert reuse_resp.status_code == 401
    assert "reuse detected" in reuse_resp.json()["detail"].lower()

    # The newly issued refresh token from the compromised family is now also revoked
    post_compromise_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated["refresh_token"]},
    )
    assert post_compromise_resp.status_code == 401


def test_logout_revokes_access_and_refresh_tokens(client: TestClient) -> None:
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"identifier": "admin@finsight.local", "password": "FinSightAdmin!2026"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    me_before = client.get("/api/v1/auth/me", headers=headers)
    assert me_before.status_code == 200

    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers=headers,
        json={"refresh_token": tokens["refresh_token"], "revoke_all": False},
    )
    assert logout_resp.status_code == 200

    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401
    assert "revoked" in me_after.json()["detail"].lower()

    refresh_after = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_after.status_code == 401
