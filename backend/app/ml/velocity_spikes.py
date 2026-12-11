"""EWMA burst and velocity spike detector for card-testing attacks."""

from __future__ import annotations

from typing import Any


def detect_ewma_velocity_spikes(
    counts: list[int],
    alpha: float = 0.3,
    spike_multiplier: float = 2.5,
) -> list[dict[str, Any]]:
    """Detect time-bucket intervals where transaction count exceeds EWMA * *spike_multiplier*."""
    if not counts:
        return []
    ewma = float(counts[0])
    spikes: list[dict[str, Any]] = []
    for idx, count in enumerate(counts):
        if idx > 0 and count > max(ewma * spike_multiplier, 3.0):
            spikes.append(
                {
                    "bucket_index": idx,
                    "count": count,
                    "ewma_baseline": round(ewma, 2),
                    "ratio": round(count / max(ewma, 1e-6), 2),
                }
            )
        ewma = alpha * float(count) + (1.0 - alpha) * ewma
    return spikes
