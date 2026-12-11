"""Tests for EWMA velocity spike detector."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.velocity_spikes import detect_ewma_velocity_spikes  # noqa: E402


def test_detect_ewma_velocity_spikes_flags_burst_bucket() -> None:
    counts = [2, 3, 2, 2, 3, 25, 3, 2]
    spikes = detect_ewma_velocity_spikes(counts, alpha=0.3, spike_multiplier=2.5)
    assert len(spikes) == 1
    assert spikes[0]["bucket_index"] == 5
    assert spikes[0]["count"] == 25
