"""Tests for duplicate payment clustering detector."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.duplicate_payment_detector import detect_duplicate_payments  # noqa: E402


def test_detect_duplicate_payments_clusters_within_window() -> None:
    t0 = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    txs = [
        {"transaction_ref": "TX-1", "customer_id": "C1", "merchant_name": "CloudCo", "amount_usd": 99.0, "transaction_time": t0},
        {"transaction_ref": "TX-2", "customer_id": "C1", "merchant_name": "CloudCo", "amount_usd": 99.0, "transaction_time": t0 + timedelta(minutes=5)},
        {"transaction_ref": "TX-3", "customer_id": "C1", "merchant_name": "CloudCo", "amount_usd": 99.0, "transaction_time": t0 + timedelta(hours=3)},
    ]
    clusters = detect_duplicate_payments(txs, window_minutes=15.0)
    assert len(clusters) == 1
    assert clusters[0]["duplicate_count"] == 2
    assert clusters[0]["transaction_refs"] == ["TX-1", "TX-2"]
