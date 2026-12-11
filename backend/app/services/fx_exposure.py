"""Multi-currency FX exposure and shock sensitivity report."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def compute_fx_exposure(
    positions: list[dict[str, Any]],
    shock_pct: float = 5.0,
) -> dict[str, Any]:
    """Aggregate USD exposure by non-USD currency and compute +/- *shock_pct* impact."""
    by_ccy: dict[str, float] = defaultdict(float)
    for pos in positions:
        ccy = str(pos["currency"]).strip().upper()
        by_ccy[ccy] += float(pos["amount_usd"])

    non_usd_exposure = sum(v for k, v in by_ccy.items() if k != "USD")
    shock_impact = round(abs(non_usd_exposure) * (shock_pct / 100.0), 2)
    breakdown = [
        {"currency": ccy, "exposure_usd": round(val, 2)}
        for ccy, val in sorted(by_ccy.items())
    ]
    return {
        "total_non_usd_exposure_usd": round(non_usd_exposure, 2),
        "shock_pct": shock_pct,
        "estimated_shock_impact_usd": shock_impact,
        "currencies": breakdown,
    }
