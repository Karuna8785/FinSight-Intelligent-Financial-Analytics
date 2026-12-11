"""OpenAPI schema contract tests for core FinSight API endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_openapi_schema_exposes_expected_core_routes(client: TestClient) -> None:
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    spec = resp.json()
    paths = spec.get("paths", {})

    for expected_path in (
        "/health",
        "/api/v1/auth/login",
        "/api/v1/transactions",
        "/api/v1/analytics/dashboard",
        "/api/v1/alerts",
    ):
        assert expected_path in paths
