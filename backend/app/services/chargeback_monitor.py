"""Card network chargeback-to-sales ratio monitor (Visa/Mastercard thresholds)."""

from __future__ import annotations

from typing import Any


def evaluate_chargeback_ratio(
    total_sales_count: int,
    chargeback_count: int,
    warning_pct: float = 0.65,
    breach_pct: float = 0.90,
) -> dict[str, Any]:
    """Compute chargeback ratio (%) and classify against card-network monitoring thresholds."""
    if total_sales_count < 0 or chargeback_count < 0:
        raise ValueError("Counts must be non-negative")
    ratio_pct = round((chargeback_count / total_sales_count) * 100.0, 4) if total_sales_count else 0.0
    if ratio_pct >= breach_pct:
        status = "breach"
    elif ratio_pct >= warning_pct:
        status = "warning"
    else:
        status = "healthy"
    return {
        "total_sales_count": total_sales_count,
        "chargeback_count": chargeback_count,
        "chargeback_ratio_pct": ratio_pct,
        "status": status,
    }
