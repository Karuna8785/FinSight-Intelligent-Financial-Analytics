"""Department and category budget variance analyzer with overspend alerts."""

from __future__ import annotations

from typing import Any


def analyze_budget_variance(
    budgets_usd: dict[str, float],
    actuals_usd: dict[str, float],
    alert_threshold_pct: float = 10.0,
) -> dict[str, Any]:
    """Compare category budgets against actual spend and flag overspends."""
    categories: list[dict[str, Any]] = []
    overspend_categories: list[str] = []

    for cat in sorted(set(budgets_usd) | set(actuals_usd)):
        budget = float(budgets_usd.get(cat, 0.0))
        actual = float(actuals_usd.get(cat, 0.0))
        variance = round(actual - budget, 2)
        variance_pct = round(((actual - budget) / budget) * 100.0, 2) if budget > 0 else 0.0
        overspent = variance_pct > alert_threshold_pct
        if overspent:
            overspend_categories.append(cat)
        categories.append(
            {
                "category": cat,
                "budget_usd": round(budget, 2),
                "actual_usd": round(actual, 2),
                "variance_usd": variance,
                "variance_pct": variance_pct,
                "overspent": overspent,
            }
        )

    return {
        "total_budget_usd": round(sum(budgets_usd.values()), 2),
        "total_actual_usd": round(sum(actuals_usd.values()), 2),
        "overspend_categories": overspend_categories,
        "categories": categories,
    }
