"""Net payment take-rate and unit economics margin calculator."""

from __future__ import annotations

from typing import Any


def compute_unit_economics(
    gross_volume_usd: float,
    fee_revenue_usd: float,
    interchange_cost_usd: float,
    fraud_loss_usd: float,
) -> dict[str, Any]:
    """Calculate net take-rate (bps) and contribution margin (%) on payment volume."""
    if gross_volume_usd <= 0:
        raise ValueError("gross_volume_usd must be > 0")
    net_contribution = fee_revenue_usd - interchange_cost_usd - fraud_loss_usd
    take_rate_bps = (fee_revenue_usd / gross_volume_usd) * 10000.0
    net_margin_pct = (net_contribution / fee_revenue_usd) * 100.0 if fee_revenue_usd > 0 else 0.0
    return {
        "gross_volume_usd": round(gross_volume_usd, 2),
        "net_contribution_usd": round(net_contribution, 2),
        "gross_take_rate_bps": round(take_rate_bps, 2),
        "net_margin_pct": round(net_margin_pct, 2),
    }
