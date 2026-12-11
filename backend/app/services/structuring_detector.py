"""AML structuring / smurfing threshold-splitting detector."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def detect_structuring_patterns(
    transactions: list[dict[str, Any]],
    reporting_threshold_usd: float = 10_000.0,
    near_threshold_floor_usd: float = 8_000.0,
    min_split_count: int = 2,
) -> list[dict[str, Any]]:
    """Detect customers splitting transactions just below *reporting_threshold_usd*."""
    by_customer: dict[str, list[float]] = defaultdict(list)
    for tx in transactions:
        amt = float(tx["amount_usd"])
        if near_threshold_floor_usd <= amt < reporting_threshold_usd:
            by_customer[str(tx["customer_id"])].append(amt)

    findings: list[dict[str, Any]] = []
    for cid, amounts in sorted(by_customer.items()):
        if len(amounts) >= min_split_count and sum(amounts) >= reporting_threshold_usd:
            findings.append(
                {
                    "customer_id": cid,
                    "split_tx_count": len(amounts),
                    "aggregate_usd": round(sum(amounts), 2),
                    "reporting_threshold_usd": reporting_threshold_usd,
                }
            )
    return findings
