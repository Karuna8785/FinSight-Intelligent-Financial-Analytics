"""Adversarial fraud burst and edge-case synthetic stress payload generator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import random
from typing import Any


def generate_adversarial_burst(
    count: int = 50,
    customer_id: str = "STRESS-CUST-1",
    seed: int = 99,
) -> list[dict[str, Any]]:
    """Generate a high-velocity burst of synthetic transactions for stress testing."""
    rng = random.Random(seed)
    base = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    payloads: list[dict[str, Any]] = []
    for idx in range(count):
        payloads.append(
            {
                "transaction_ref": f"STRESS-{seed}-{idx:05d}",
                "customer_id": customer_id,
                "merchant_name": f"StressMerchant-{idx % 3}",
                "amount_usd": round(rng.choice([0.99, 9850.0, 14999.99]), 2),
                "currency": rng.choice(["USD", "EUR", "JPY"]),
                "transaction_time": base + timedelta(seconds=idx * 5),
            }
        )
    return payloads
