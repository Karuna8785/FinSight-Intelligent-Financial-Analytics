"""Fuzzy payment reconciliation matcher with amount and timestamp tolerance."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _to_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def match_fuzzy_settlements(
    internal_txs: list[dict[str, Any]],
    gateway_records: list[dict[str, Any]],
    amount_tolerance_usd: float = 1.0,
    max_hours_delta: float = 48.0,
) -> dict[str, Any]:
    """Match internal transactions to gateway settlements within tolerance windows."""
    used_gateway_ids: set[str] = set()
    matched: list[dict[str, Any]] = []
    unmatched_internal: list[str] = []

    for tx in internal_txs:
        tx_ref = str(tx["transaction_ref"])
        tx_amt = float(tx["amount_usd"])
        tx_time = _to_utc(tx["transaction_time"])

        best_match: dict[str, Any] | None = None
        best_score = float("inf")
        for rec in gateway_records:
            ext_id = str(rec["external_payment_id"])
            if ext_id in used_gateway_ids:
                continue
            amt_diff = abs(tx_amt - float(rec["amount_usd"]))
            hrs_diff = abs((_to_utc(rec["settled_at"]) - tx_time).total_seconds()) / 3600.0
            if amt_diff <= amount_tolerance_usd and hrs_diff <= max_hours_delta:
                score = amt_diff + (hrs_diff * 0.01)
                if score < best_score:
                    best_score = score
                    best_match = rec

        if best_match is not None:
            ext_id = str(best_match["external_payment_id"])
            used_gateway_ids.add(ext_id)
            matched.append(
                {
                    "transaction_ref": tx_ref,
                    "external_payment_id": ext_id,
                    "discrepancy_usd": round(tx_amt - float(best_match["amount_usd"]), 2),
                }
            )
        else:
            unmatched_internal.append(tx_ref)

    return {
        "matched_count": len(matched),
        "unmatched_count": len(unmatched_internal),
        "matched": matched,
        "unmatched_internal": unmatched_internal,
    }
