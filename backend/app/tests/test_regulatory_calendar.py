"""Tests for regulatory filing deadline tracker."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.regulatory_calendar import compute_sar_filing_deadlines  # noqa: E402


def test_compute_sar_filing_deadlines_statuses() -> None:
    today = date(2026, 12, 11)
    items = [
        {"case_number": "SAR-1", "detected_on": today - timedelta(days=32)},
        {"case_number": "SAR-2", "detected_on": today - timedelta(days=27)},
        {"case_number": "SAR-3", "detected_on": today - timedelta(days=5)},
    ]
    res = compute_sar_filing_deadlines(items, today=today)
    assert [r["status"] for r in res] == ["overdue", "urgent", "on_track"]
    assert res[0]["days_remaining"] == -2
