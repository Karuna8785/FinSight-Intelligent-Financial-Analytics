"""Unit tests for rolling-window behavioral feature extractor."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.rolling_features import compute_rolling_window_features  # noqa: E402


def test_rolling_window_features_1h_24h_7d() -> None:
    ref = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    history = [
        {"amount_usd": 100.0, "transaction_time": ref - timedelta(minutes=20)},
        {"amount_usd": 250.0, "transaction_time": ref - timedelta(hours=6)},
        {"amount_usd": 400.0, "transaction_time": ref - timedelta(days=3)},
        {"amount_usd": 999.0, "transaction_time": ref - timedelta(days=10)},  # outside 7d
    ]
    feats = compute_rolling_window_features(history, ref)
    assert feats["tx_count_1h"] == 1.0
    assert feats["spend_sum_1h"] == 100.0
    assert feats["tx_count_24h"] == 2.0
    assert feats["spend_sum_24h"] == 350.0
    assert feats["tx_count_7d"] == 3.0
    assert feats["spend_sum_7d"] == 750.0
    assert feats["max_amount_7d"] == 400.0
    assert feats["velocity_ratio_24h_to_7d_avg"] > 0.0
