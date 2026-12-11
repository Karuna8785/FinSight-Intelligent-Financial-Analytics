"""Tumbling-window streaming transaction volume and fraud-count aggregator."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def aggregate_tumbling_windows(
    events: list[dict[str, Any]],
    window_seconds: int = 60,
) -> list[dict[str, Any]]:
    """Aggregate streaming transaction events into fixed *window_seconds* buckets."""
    if window_seconds < 1:
        raise ValueError("window_seconds must be >= 1")
    buckets: dict[int, dict[str, Any]] = defaultdict(
        lambda: {"tx_count": 0, "volume_usd": 0.0, "flagged_count": 0}
    )
    for ev in events:
        ts = int(ev["epoch_seconds"])
        bucket_start = (ts // window_seconds) * window_seconds
        b = buckets[bucket_start]
        b["tx_count"] += 1
        b["volume_usd"] += float(ev["amount_usd"])
        if ev.get("is_suspicious"):
            b["flagged_count"] += 1

    return [
        {
            "window_start_epoch": start,
            "tx_count": data["tx_count"],
            "volume_usd": round(data["volume_usd"], 2),
            "flagged_count": data["flagged_count"],
        }
        for start, data in sorted(buckets.items())
    ]
