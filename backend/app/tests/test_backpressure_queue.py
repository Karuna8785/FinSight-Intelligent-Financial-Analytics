"""Tests for bounded backpressure queue."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.backpressure_queue import BackpressureQueue  # noqa: E402


def test_backpressure_queue_reject_and_drop_oldest() -> None:
    q_rej: BackpressureQueue[int] = BackpressureQueue(maxsize=2, policy="reject")
    assert q_rej.push(1) is True
    assert q_rej.push(2) is True
    assert q_rej.push(3) is False
    assert q_rej.dropped_count == 1
    assert q_rej.pop() == 1

    q_drop: BackpressureQueue[int] = BackpressureQueue(maxsize=2, policy="drop_oldest")
    q_drop.push(1)
    q_drop.push(2)
    assert q_drop.push(3) is True
    assert q_drop.dropped_count == 1
    assert q_drop.pop() == 2
