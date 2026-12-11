"""Tests for RFM customer segment profiler."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.segment_profiles import build_rfm_profiles  # noqa: E402


def test_build_rfm_profiles_classifies_vip_and_at_risk() -> None:
    ref = datetime(2026, 12, 11, tzinfo=timezone.utc)
    txs = [
        {"customer_id": "C1", "amount_usd": 2000.0, "transaction_time": ref - timedelta(days=1)},
        {"customer_id": "C1", "amount_usd": 2000.0, "transaction_time": ref - timedelta(days=2)},
        {"customer_id": "C1", "amount_usd": 1500.0, "transaction_time": ref - timedelta(days=3)},
        {"customer_id": "C2", "amount_usd": 120.0, "transaction_time": ref - timedelta(days=45)},
    ]
    profiles = {p["customer_id"]: p for p in build_rfm_profiles(txs, ref)}
    assert profiles["C1"]["segment_tier"] == "vip"
    assert profiles["C1"]["frequency"] == 3
    assert profiles["C2"]["segment_tier"] == "at_risk"
    assert profiles["C2"]["recency_days"] == 45.0
