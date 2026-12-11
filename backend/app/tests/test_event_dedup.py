"""Tests for sliding-window event deduplicator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.event_dedup import EventDeduplicator  # noqa: E402


def test_event_dedup_window_and_expiry() -> None:
    dedup = EventDeduplicator(window_seconds=60.0)
    assert dedup.is_duplicate("evt-1", now=0.0) is False
    assert dedup.is_duplicate("evt-1", now=10.0) is True
    assert dedup.is_duplicate("evt-1", now=61.0) is False
