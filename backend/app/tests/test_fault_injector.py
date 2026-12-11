"""Tests for deterministic chaos fault injector."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.fault_injector import FaultInjector  # noqa: E402


def test_fault_injector_rates() -> None:
    safe = FaultInjector(failure_rate=0.0, seed=1)
    safe.maybe_fail()
    assert safe.injected_count == 0

    always = FaultInjector(failure_rate=1.0, seed=1)
    with pytest.raises(RuntimeError, match="db_timeout"):
        always.maybe_fail("db_timeout")
    assert always.injected_count == 1
