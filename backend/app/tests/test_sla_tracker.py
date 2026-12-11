"""Tests for investigation SLA breach tracker."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.sla_tracker import evaluate_investigation_slas  # noqa: E402


def test_evaluate_investigation_slas_identifies_breach_and_at_risk() -> None:
    now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    cases = [
        {"case_number": "C-1", "priority": "critical", "status": "open", "created_at": now - timedelta(hours=6)},
        {"case_number": "C-2", "priority": "high", "status": "open", "created_at": now - timedelta(hours=20)},
        {"case_number": "C-3", "priority": "critical", "status": "resolved", "created_at": now - timedelta(hours=40)},
    ]
    res = evaluate_investigation_slas(cases, now=now)
    assert res["breached_count"] == 1
    assert res["breached"][0]["case_number"] == "C-1"
    assert res["at_risk_count"] == 1
    assert res["at_risk"][0]["case_number"] == "C-2"
