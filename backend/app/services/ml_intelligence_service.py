"""Database-backed ML drift monitoring, anomaly ensemble, threshold optimization, and clustering."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import asc, select
from sqlalchemy.orm import Session, joinedload

from app.ml.intelligence import (
    cluster_customer_personas,
    compute_psi,
    detect_anomalies_isolation_forest,
    optimize_cost_threshold,
)
from app.models.customer import Customer
from app.models.fraud import FraudPrediction
from app.models.transaction import Transaction


def get_feature_drift_report(db: Session) -> dict[str, Any]:
    """Compare earlier baseline transactions against recent transactions via PSI."""
    txs = list(db.scalars(select(Transaction).order_by(asc(Transaction.id))).all())
    midpoint = len(txs) // 2
    baseline = txs[:midpoint]
    recent = txs[midpoint:]

    amount_psi = compute_psi(
        [float(t.amount_usd) for t in baseline],
        [float(t.amount_usd) for t in recent],
    )
    hour_psi = compute_psi(
        [float(t.transaction_time.hour) for t in baseline],
        [float(t.transaction_time.hour) for t in recent],
    )
    overall_status = (
        "significant_drift"
        if "significant_drift" in {amount_psi["status"], hour_psi["status"]}
        else "moderate_drift"
        if "moderate_drift" in {amount_psi["status"], hour_psi["status"]}
        else "stable"
    )
    return {
        "overall_status": overall_status,
        "baseline_window_size": len(baseline),
        "recent_window_size": len(recent),
        "features": {
            "amount_usd": amount_psi,
            "hour_of_day": hour_psi,
        },
    }


def get_isolation_forest_anomalies(db: Session, contamination: float = 0.12) -> dict[str, Any]:
    """Detect multivariate transaction anomalies using unsupervised Isolation Forest."""
    txs = list(
        db.scalars(select(Transaction).options(joinedload(Transaction.customer))).all()
    )
    records = [
        {
            "transaction_id": tx.id,
            "transaction_ref": tx.transaction_ref,
            "amount_usd": float(tx.amount_usd),
            "hour_of_day": tx.transaction_time.hour,
            "is_cross_border": int(
                tx.customer is not None and tx.country.upper() != tx.customer.country.upper()
            ),
            "is_high_risk_channel": int(tx.channel in {"wire", "crypto"}),
        }
        for tx in txs
    ]
    anomalies = detect_anomalies_isolation_forest(records, contamination=contamination)
    return {
        "algorithm": "IsolationForest",
        "total_evaluated": len(records),
        "anomaly_count": len(anomalies),
        "anomalies": anomalies[:50],
    }


def get_customer_segmentation(db: Session, n_clusters: int = 4) -> dict[str, Any]:
    """Segment all customers using K-Means spending & risk behavior features."""
    customers = list(db.scalars(select(Customer)).all())
    txs = list(db.scalars(select(Transaction)).all())
    by_customer: dict[int, list[Transaction]] = defaultdict(list)
    for tx in txs:
        by_customer[tx.customer_id].append(tx)

    feature_rows: list[dict[str, Any]] = []
    for cust in customers:
        c_txs = by_customer.get(cust.id, [])
        cnt = len(c_txs)
        total_spend = round(sum(float(t.amount_usd) for t in c_txs), 2)
        avg_ticket = round(total_spend / cnt, 2) if cnt else 0.0
        suspicious_ratio = round(sum(1 for t in c_txs if t.is_suspicious) / cnt, 4) if cnt else 0.0
        feature_rows.append(
            {
                "customer_id": cust.id,
                "customer_code": cust.customer_code,
                "full_name": cust.full_name,
                "tx_count": cnt,
                "total_spend_usd": total_spend,
                "avg_ticket_usd": avg_ticket,
                "suspicious_ratio": suspicious_ratio,
            }
        )

    segmented = cluster_customer_personas(feature_rows, n_clusters=n_clusters)
    persona_counts: dict[str, int] = defaultdict(int)
    for item in segmented:
        persona_counts[item["persona"]] += 1

    return {
        "algorithm": "KMeans",
        "customer_count": len(segmented),
        "persona_summary": dict(persona_counts),
        "customers": segmented,
    }


def run_cost_threshold_optimization(
    db: Session,
    *,
    false_positive_cost: float = 15.0,
    false_negative_cost: float = 450.0,
) -> dict[str, Any]:
    """Optimize fraud decision threshold using stored predictions and transaction labels."""
    preds = list(db.scalars(select(FraudPrediction)).all())
    tx_suspicious = dict(db.execute(select(Transaction.id, Transaction.is_suspicious)).all())

    y_true: list[int] = []
    probs: list[float] = []
    for pred in preds:
        if pred.transaction_id in tx_suspicious:
            y_true.append(1 if tx_suspicious[pred.transaction_id] else 0)
            probs.append(float(pred.fraud_probability))

    if not y_true:
        # Fallback synthetic calibration curve when no persisted predictions exist yet
        y_true = [0, 0, 0, 0, 1, 1, 1, 0, 1, 0]
        probs = [0.08, 0.15, 0.28, 0.42, 0.55, 0.81, 0.92, 0.61, 0.37, 0.12]

    return optimize_cost_threshold(
        y_true,
        probs,
        false_positive_cost=false_positive_cost,
        false_negative_cost=false_negative_cost,
    )
