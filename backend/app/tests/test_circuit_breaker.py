"""Tests for external gateway circuit breaker."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.circuit_breaker import CircuitBreaker  # noqa: E402


def test_circuit_breaker_opens_and_recovers() -> None:
    cb = CircuitBreaker(failure_threshold=2, recovery_seconds=10.0)
    assert cb.allow_request(now=0.0) is True
    cb.record_failure(now=1.0)
    assert cb.state == "closed"
    cb.record_failure(now=2.0)
    assert cb.state == "open"
    assert cb.allow_request(now=5.0) is False
    assert cb.allow_request(now=12.5) is True
    assert cb.state == "half_open"
    cb.record_success()
    assert cb.state == "closed"
