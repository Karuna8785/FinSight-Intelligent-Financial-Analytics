"""RFM (Recency, Frequency, Monetary) customer segment profiler."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any


def build_rfm_profiles(
    transactions: list[dict[str, Any]],
    reference_time: datetime,
) -> list[dict[str, Any]]:
    """Aggregate Recency (days), Frequency (count), and Monetary (USD) per customer."""
    ref = (
        reference_time.replace(tzinfo=timezone.utc)
        if reference_time.tzinfo is None
        else reference_time.astimezone(timezone.utc)
    )
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for tx in transactions:
        grouped[str(tx["customer_id"])].append(tx)

    profiles: list[dict[str, Any]] = []
    for cid, items in sorted(grouped.items()):
        times = [
            (
                item["transaction_time"].replace(tzinfo=timezone.utc)
                if item["transaction_time"].tzinfo is None
                else item["transaction_time"].astimezone(timezone.utc)
            )
            for item in items
        ]
        recency_days = round(max((ref - max(times)).total_seconds() / 86400.0, 0.0), 2)
        frequency = len(items)
        monetary = round(sum(float(i["amount_usd"]) for i in items), 2)
        tier = (
            "vip"
            if monetary >= 5000 and frequency >= 3
            else ("at_risk" if recency_days > 30 else "active")
        )
        profiles.append(
            {
                "customer_id": cid,
                "recency_days": recency_days,
                "frequency": frequency,
                "monetary_usd": monetary,
                "segment_tier": tier,
            }
        )
    return profiles
