"""Tests for correlation-ID logging, security headers, and sliding-window rate limiting."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.middleware.rate_limiter import RateLimitMiddleware, SlidingWindowRateLimiter


def test_correlation_id_and_security_headers_present(client: TestClient) -> None:
    resp = client.get("/health", headers={"X-Correlation-ID": "corr-test-123"})
    assert resp.status_code == 200
    assert resp.headers["X-Correlation-ID"] == "corr-test-123"
    assert float(resp.headers["X-Process-Time-Ms"]) >= 0.0
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]


def test_sliding_window_rate_limiter_blocks_over_threshold() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=3, window_seconds=60)
    assert limiter.check("ip:10.0.0.1", now=100.0) == (True, 2, 0)
    assert limiter.check("ip:10.0.0.1", now=101.0) == (True, 1, 0)
    assert limiter.check("ip:10.0.0.1", now=102.0) == (True, 0, 0)
    allowed, remaining, retry_after = limiter.check("ip:10.0.0.1", now=103.0)
    assert allowed is False
    assert remaining == 0
    assert retry_after >= 1

    # Window slides past 100.0 at t=161.0 -> allowed again
    assert limiter.check("ip:10.0.0.1", now=161.0)[0] is True


def test_rate_limit_middleware_returns_429() -> None:
    mini_app = FastAPI()
    mini_app.add_middleware(RateLimitMiddleware, max_requests=2, window_seconds=60)

    @mini_app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "true"}

    with TestClient(mini_app) as test_client:
        assert test_client.get("/ping").status_code == 200
        assert test_client.get("/ping").status_code == 200
        blocked = test_client.get("/ping")
        assert blocked.status_code == 429
        assert blocked.headers["Retry-After"]
        assert blocked.headers["X-RateLimit-Remaining"] == "0"
