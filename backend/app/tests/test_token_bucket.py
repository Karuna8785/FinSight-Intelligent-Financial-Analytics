"""Tests for per-tenant token-bucket rate limiter."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.token_bucket import TokenBucketLimiter  # noqa: E402


def test_token_bucket_burst_and_refill() -> None:
    limiter = TokenBucketLimiter(capacity=2.0, refill_rate_per_sec=1.0)
    assert limiter.allow("tenant-a", now=0.0) is True
    assert limiter.allow("tenant-a", now=0.0) is True
    assert limiter.allow("tenant-a", now=0.0) is False
    assert limiter.allow("tenant-a", now=1.2) is True
    assert limiter.allow("tenant-b", now=0.0) is True
