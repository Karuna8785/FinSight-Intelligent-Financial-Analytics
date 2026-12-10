"""Database-driven main financial dashboard aggregation service."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.governance import Alert
from app.models.investigation import Investigation
from app.models.transaction import Transaction


def get_dashboard_overview(
    db: Session,
    *,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> dict[str, Any]:
    """Compute all dashboard KPIs and monthly series directly from database queries."""
    stmt = select(Transaction)
    if date_from is not None:
        stmt = stmt.where(Transaction.transaction_time >= date_from)
    if date_to is not None:
        stmt = stmt.where(Transaction.transaction_time <= date_to)

    txs = list(db.scalars(stmt.order_by(Transaction.transaction_time)).all())

    total_tx = len(txs)
    total_value = round(sum(t.amount_usd for t in txs), 2)
    successful = sum(1 for t in txs if t.status == "completed")
    failed = sum(1 for t in txs if t.status == "failed")
    pending = sum(1 for t in txs if t.status == "pending")
    suspicious = sum(1 for t in txs if t.is_suspicious or t.status == "flagged")
    fraud_rate = round((suspicious / total_tx) * 100.0, 2) if total_tx else 0.0

    total_revenue = round(
        sum(t.amount_usd for t in txs if t.direction == "inflow" and t.status != "failed"), 2
    )
    total_outflow = round(
        sum(t.amount_usd for t in txs if t.direction == "outflow" and t.status != "failed"), 2
    )
    net_cash_flow = round(total_revenue - total_outflow, 2)

    unread_alerts = int(
        db.scalar(select(func.count(Alert.id)).where(Alert.status == "unread")) or 0
    )
    open_investigations = int(
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.status.in_(["open", "in_review", "escalated"])
            )
        )
        or 0
    )

    monthly_map: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"volume": 0, "revenue_usd": 0.0, "outflow_usd": 0.0, "suspicious": 0}
    )
    channel_map: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"count": 0, "value_usd": 0.0}
    )
    status_map: dict[str, int] = defaultdict(int)

    for tx in txs:
        m_key = tx.transaction_time.strftime("%Y-%m")
        monthly_map[m_key]["volume"] += 1
        if tx.direction == "inflow" and tx.status != "failed":
            monthly_map[m_key]["revenue_usd"] += tx.amount_usd
        elif tx.direction == "outflow" and tx.status != "failed":
            monthly_map[m_key]["outflow_usd"] += tx.amount_usd
        if tx.is_suspicious or tx.status == "flagged":
            monthly_map[m_key]["suspicious"] += 1

        channel_map[tx.channel]["count"] += 1
        channel_map[tx.channel]["value_usd"] += tx.amount_usd
        status_map[tx.status] += 1

    monthly_performance = [
        {
            "month": month,
            "volume": int(vals["volume"]),
            "revenue_usd": round(float(vals["revenue_usd"]), 2),
            "outflow_usd": round(float(vals["outflow_usd"]), 2),
            "net_usd": round(float(vals["revenue_usd"]) - float(vals["outflow_usd"]), 2),
            "suspicious": int(vals["suspicious"]),
        }
        for month, vals in sorted(monthly_map.items())
    ]

    channel_breakdown = [
        {
            "channel": ch,
            "count": int(vals["count"]),
            "value_usd": round(float(vals["value_usd"]), 2),
        }
        for ch, vals in sorted(channel_map.items(), key=lambda x: -x[1]["value_usd"])
    ]

    status_breakdown = [
        {"status": st, "count": int(cnt)}
        for st, cnt in sorted(status_map.items(), key=lambda x: -x[1])
    ]

    return {
        "total_transactions": total_tx,
        "total_value_usd": total_value,
        "successful_transactions": successful,
        "failed_transactions": failed,
        "pending_transactions": pending,
        "suspicious_transactions": suspicious,
        "fraud_detection_rate_pct": fraud_rate,
        "total_revenue_usd": total_revenue,
        "total_outflow_usd": total_outflow,
        "net_cash_flow_usd": net_cash_flow,
        "unread_alerts": unread_alerts,
        "open_investigations": open_investigations,
        "monthly_performance": monthly_performance,
        "channel_breakdown": channel_breakdown,
        "status_breakdown": status_breakdown,
    }
