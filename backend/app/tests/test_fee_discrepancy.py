"""Tests for settlement fee discrepancy analyzer."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.fee_discrepancy_analyzer import analyze_settlement_fees  # noqa: E402


def test_analyze_settlement_fees_flags_overcharges() -> None:
    report = analyze_settlement_fees(
        [
            {"payment_id": "P-1", "gross_amount_usd": 100.0, "actual_fee_usd": 3.20},
            {"payment_id": "P-2", "gross_amount_usd": 100.0, "actual_fee_usd": 4.50},
        ],
        contract_bps=290.0,
        fixed_fee_usd=0.30,
    )
    assert report["overcharge_count"] == 1
    assert report["total_overcharge_usd"] == 1.30
    assert report["overcharges"][0]["payment_id"] == "P-2"
