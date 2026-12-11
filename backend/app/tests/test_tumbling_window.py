"""Tests for tumbling-window streaming aggregator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.tumbling_window import aggregate_tumbling_windows  # noqa: E402


def test_aggregate_tumbling_windows_buckets_events() -> None:
    events = [
        {"epoch_seconds": 65, "amount_usd": 100.0, "is_suspicious": False},
        {"epoch_seconds": 90, "amount_usd": 250.0, "is_suspicious": True},
        {"epoch_seconds": 130, "amount_usd": 50.0, "is_suspicious": False},
    ]
    windows = aggregate_tumbling_windows(events, window_seconds=60)
    assert len(windows) == 2
    assert windows[0] == {
        "window_start_epoch": 60,
        "tx_count": 2,
        "volume_usd": 350.0,
        "flagged_count": 1,
    }
