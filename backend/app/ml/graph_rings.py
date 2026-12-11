"""Fraud ring indicator detector using bipartite customer-entity graph analysis."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def detect_fraud_ring_clusters(
    events: list[dict[str, Any]],
    min_shared_customers: int = 3,
) -> list[dict[str, Any]]:
    """Detect shared merchants/devices/IPs linked to >= *min_shared_customers* accounts."""
    entity_to_customers: dict[str, set[str]] = defaultdict(set)
    entity_to_volume: dict[str, float] = defaultdict(float)

    for ev in events:
        customer = str(ev["customer_id"])
        amount = float(ev.get("amount_usd", 0.0))
        for key in ("device_id", "ip_address", "merchant_name"):
            val = ev.get(key)
            if val:
                node_id = f"{key}:{val}"
                entity_to_customers[node_id].add(customer)
                entity_to_volume[node_id] += amount

    clusters: list[dict[str, Any]] = []
    for node_id, customers in entity_to_customers.items():
        if len(customers) >= min_shared_customers:
            entity_type, entity_value = node_id.split(":", 1)
            clusters.append(
                {
                    "entity_type": entity_type,
                    "entity_value": entity_value,
                    "shared_customer_count": len(customers),
                    "customers": sorted(customers),
                    "total_volume_usd": round(entity_to_volume[node_id], 2),
                }
            )

    return sorted(clusters, key=lambda c: c["shared_customer_count"], reverse=True)
