"""Tests for exponential backoff and retry policy."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.retry_policy import compute_backoff_seconds, execute_with_retries  # noqa: E402


def test_retry_policy_backoff_and_eventual_success() -> None:
    delay = compute_backoff_seconds(attempt=2, base_delay=0.5, max_delay=10.0, jitter_seed=7)
    assert 0.0 <= delay <= 2.0

    attempts = {"count": 0}

    def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("transient")
        return "ok"

    assert execute_with_retries(flaky, max_attempts=3) == "ok"

    with pytest.raises(RuntimeError, match="transient"):
        execute_with_retries(lambda: (_ for _ in ()).throw(RuntimeError("transient")), max_attempts=2)
