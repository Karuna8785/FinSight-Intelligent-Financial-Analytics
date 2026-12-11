"""Merchant concentration and Herfindahl-Hirschman Index (HHI) risk analyzer."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def compute_merchant_concentration(transactions: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute merchant volume shares and HHI (0..10,000) concentration risk."""
    by_merchant: dict[str, float] = defaultdict(float)
    for tx in transactions:
        by_merchant[str(tx["merchant_name"])] += float(tx["amount_usd"])

    total_volume = sum(by_merchant.values())
    if total_volume <= 0:
        return {"hhi": 0.0, "concentration_level": "low", "top_merchants": []}

    shares: list[dict[str, Any]] = []
    hhi = 0.0
    for merchant, volume in by_merchant.items():
        pct = (volume / total_volume) * 100.0
        hhi += pct**2
        shares.append(
            {
                "merchant_name": merchant,
                "volume_usd": round(volume, 2),
                "share_pct": round(pct, 2),
            }
        )

    shares.sort(key=lambda s: s["share_pct"], reverse=True)
    level = "high" if hhi >= 2500 else ("moderate" if hhi >= 1500 else "low")
    return {
        "hhi": round(hhi, 2),
        "concentration_level": level,
        "top_merchants": shares[:5],
    }
