"""Duplicate payment clustering detector within sliding time windows."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Any


def _to_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def detect_duplicate_payments(
    transactions: list[dict[str, Any]],
    window_minutes: float = 15.0,
) -> list[dict[str, Any]]:
    """Group transactions sharing (customer_id, merchant_name, amount_usd) within *window_minutes*."""
    buckets: dict[tuple[str, str, float], list[dict[str, Any]]] = defaultdict(list)
    for tx in transactions:
        key = (
            str(tx["customer_id"]),
            str(tx["merchant_name"]).strip().lower(),
            round(float(tx["amount_usd"]), 2),
        )
        buckets[key].append(tx)

    clusters: list[dict[str, Any]] = []
    for (customer_id, merchant, amount), items in buckets.items():
        if len(items) < 2:
            continue
        ordered = sorted(items, key=lambda x: _to_utc(x["transaction_time"]))
        current_group = [ordered[0]]
        for nxt in ordered[1:]:
            prev_t = _to_utc(current_group[-1]["transaction_time"])
            nxt_t = _to_utc(nxt["transaction_time"])
            if (nxt_t - prev_t).total_seconds() <= window_minutes * 60.0:
                current_group.append(nxt)
            else:
                if len(current_group) >= 2:
                    clusters.append(_format_cluster(customer_id, merchant, amount, current_group))
                current_group = [nxt]
        if len(current_group) >= 2:
            clusters.append(_format_cluster(customer_id, merchant, amount, current_group))

    return clusters


def _format_cluster(
    customer_id: str,
    merchant: str,
    amount: float,
    group: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "customer_id": customer_id,
        "merchant_name": merchant,
        "amount_usd": amount,
        "duplicate_count": len(group),
        "transaction_refs": [str(g["transaction_ref"]) for g in group],
    }
