"""Tests for fuzzy payment reconciliation matcher."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.fuzzy_reconciliation import match_fuzzy_settlements  # noqa: E402


def test_match_fuzzy_settlements_within_tolerance() -> None:
    t0 = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    internal = [
        {"transaction_ref": "TX-1", "amount_usd": 100.0, "transaction_time": t0},
        {"transaction_ref": "TX-2", "amount_usd": 500.0, "transaction_time": t0},
    ]
    gateway = [
        {
            "external_payment_id": "GW-1",
            "amount_usd": 99.5,
            "settled_at": t0 + timedelta(hours=6),
        },
        {
            "external_payment_id": "GW-2",
            "amount_usd": 450.0,  # outside $1 tolerance
            "settled_at": t0 + timedelta(hours=1),
        },
    ]
    res = match_fuzzy_settlements(internal, gateway, amount_tolerance_usd=1.0, max_hours_delta=24.0)
    assert res["matched_count"] == 1
    assert res["unmatched_internal"] == ["TX-2"]
    assert res["matched"][0]["discrepancy_usd"] == 0.5
