"""Tests for streaming DLQ sink and quarantine routing."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.stream_dlq_sink import StreamDLQSink  # noqa: E402


def test_stream_dlq_sink_quarantines_after_max_retries() -> None:
    sink = StreamDLQSink(max_retries=3)
    assert sink.record_failure("e1", {"x": 1}, "timeout", attempt=1) == "retry_scheduled"
    assert sink.record_failure("e1", {"x": 1}, "timeout", attempt=3) == "quarantined"
    assert len(sink.retry_queue) == 1
    assert len(sink.quarantine) == 1
