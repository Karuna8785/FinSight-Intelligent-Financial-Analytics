"""Tests for event-time watermark tracker."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.watermark_tracker import WatermarkTracker  # noqa: E402


def test_watermark_tracker_detects_late_events() -> None:
    tracker = WatermarkTracker(allowed_lateness_seconds=20)
    assert tracker.observe(100) is True
    assert tracker.watermark_epoch == 80
    assert tracker.observe(85) is True  # within slack
    assert tracker.observe(70) is False  # late
    assert tracker.late_count == 1
