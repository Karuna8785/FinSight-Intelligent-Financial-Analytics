"""Expense pattern analysis and statistical spending anomaly detection service."""

from __future__ import annotations

from collections import defaultdict
import math
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.transaction import Transaction


def get_expense_analytics(db: Session) -> dict[str, Any]:
    """Analyze outflow spending categories, monthly trends, merchants, customers, and anomalies."""
    outflows = list(
        db.scalars(
            select(Transaction)
            .options(joinedload(Transaction.customer))
            .where(Transaction.direction == "outflow", Transaction.status != "failed")
            .order_by(Transaction.transaction_time)
        ).all()
    )

    total_expense = round(sum(t.amount_usd for t in outflows), 2)
    avg_expense = round(total_expense / len(outflows), 2) if outflows else 0.0

    cat_map: dict[str, list[float]] = defaultdict(list)
    month_map: dict[str, dict[str, float | int]] = defaultdict(lambda: {"amount_usd": 0.0, "count": 0})
    merchant_map: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"amount_usd": 0.0, "count": 0, "suspicious_count": 0, "category": ""}
    )
    cust_map: dict[int, dict[str, Any]] = defaultdict(
        lambda: {"name": "", "amount_usd": 0.0, "count": 0, "suspicious_count": 0}
    )

    for tx in outflows:
        cat_map[tx.merchant_category].append(tx.amount_usd)
        m_key = tx.transaction_time.strftime("%Y-%m")
        month_map[m_key]["amount_usd"] += tx.amount_usd
        month_map[m_key]["count"] += 1

        merchant_map[tx.merchant_name]["amount_usd"] += tx.amount_usd
        merchant_map[tx.merchant_name]["count"] += 1
        merchant_map[tx.merchant_name]["category"] = tx.merchant_category
        if tx.is_suspicious:
            merchant_map[tx.merchant_name]["suspicious_count"] += 1

        cust_entry = cust_map[tx.customer_id]
        cust_entry["name"] = tx.customer.full_name if tx.customer else f"Customer #{tx.customer_id}"
        cust_entry["amount_usd"] += tx.amount_usd
        cust_entry["count"] += 1
        if tx.is_suspicious:
            cust_entry["suspicious_count"] += 1

    by_category = []
    cat_stats: dict[str, tuple[float, float]] = {}
    for cat, amounts in cat_map.items():
        cat_sum = sum(amounts)
        mean = cat_sum / len(amounts)
        variance = sum((a - mean) ** 2 for a in amounts) / max(1, len(amounts))
        std = math.sqrt(variance)
        cat_stats[cat] = (mean, std)
        by_category.append(
            {
                "category": cat,
                "total_usd": round(cat_sum, 2),
                "transaction_count": len(amounts),
                "average_usd": round(mean, 2),
                "share_pct": round((cat_sum / total_expense) * 100.0, 1) if total_expense else 0.0,
            }
        )
    by_category.sort(key=lambda x: -x["total_usd"])

    monthly_trends = [
        {
            "month": m,
            "total_expense_usd": round(float(vals["amount_usd"]), 2),
            "transaction_count": int(vals["count"]),
        }
        for m, vals in sorted(month_map.items())
    ]

    top_merchants = [
        {
            "merchant_name": m_name,
            "category": info["category"],
            "total_usd": round(float(info["amount_usd"]), 2),
            "transaction_count": int(info["count"]),
            "suspicious_count": int(info["suspicious_count"]),
        }
        for m_name, info in sorted(
            merchant_map.items(), key=lambda x: -float(x[1]["amount_usd"])
        )[:10]
    ]

    customer_spending = [
        {
            "customer_id": cid,
            "customer_name": info["name"],
            "total_expense_usd": round(float(info["amount_usd"]), 2),
            "transaction_count": int(info["count"]),
            "average_expense_usd": round(float(info["amount_usd"]) / max(1, int(info["count"])), 2),
            "suspicious_count": int(info["suspicious_count"]),
        }
        for cid, info in sorted(cust_map.items(), key=lambda x: -float(x[1]["amount_usd"]))
    ]

    # Identify statistical unusual spending (z-score >= 1.75 within category)
    unusual_patterns: list[dict[str, Any]] = []
    for tx in outflows:
        mean, std = cat_stats[tx.merchant_category]
        if std > 0:
            z_score = (tx.amount_usd - mean) / std
            if z_score >= 1.75:
                unusual_patterns.append(
                    {
                        "transaction_id": tx.id,
                        "transaction_ref": tx.transaction_ref,
                        "customer_name": tx.customer.full_name if tx.customer else "",
                        "merchant_name": tx.merchant_name,
                        "merchant_category": tx.merchant_category,
                        "amount_usd": tx.amount_usd,
                        "category_mean_usd": round(mean, 2),
                        "z_score": round(z_score, 2),
                        "reason": f"{z_score:.1f}x std-dev above {tx.merchant_category} mean",
                    }
                )
    unusual_patterns.sort(key=lambda x: -x["z_score"])

    return {
        "total_expense_usd": total_expense,
        "average_expense_usd": avg_expense,
        "by_category": by_category,
        "monthly_trends": monthly_trends,
        "top_merchants": top_merchants,
        "customer_spending": customer_spending,
        "unusual_patterns": unusual_patterns[:15],
    }
