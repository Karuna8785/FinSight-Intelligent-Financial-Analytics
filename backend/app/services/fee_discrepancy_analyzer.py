"""Settlement fee contract vs actual gateway fee discrepancy analyzer."""

from __future__ import annotations

from typing import Any


def analyze_settlement_fees(
    records: list[dict[str, Any]],
    contract_bps: float = 290.0,
    fixed_fee_usd: float = 0.30,
    tolerance_usd: float = 0.05,
) -> dict[str, Any]:
    """Compare actual gateway fees against contracted bps + fixed fee."""
    overcharges: list[dict[str, Any]] = []
    total_overcharge = 0.0

    for rec in records:
        gross = float(rec["gross_amount_usd"])
        actual_fee = float(rec["actual_fee_usd"])
        expected_fee = round((gross * (contract_bps / 10000.0)) + fixed_fee_usd, 2)
        variance = round(actual_fee - expected_fee, 2)
        if variance > tolerance_usd:
            total_overcharge += variance
            overcharges.append(
                {
                    "payment_id": rec["payment_id"],
                    "expected_fee_usd": expected_fee,
                    "actual_fee_usd": actual_fee,
                    "overcharge_usd": variance,
                }
            )

    return {
        "checked_count": len(records),
        "overcharge_count": len(overcharges),
        "total_overcharge_usd": round(total_overcharge, 2),
        "overcharges": overcharges,
    }
