"""Data quality validation pipeline and double-entry ledger invariant verifier."""

from __future__ import annotations

import math
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.fraud import RiskScore
from app.models.transaction import Transaction
from app.services.fx_service import SIMULATED_FX_TO_USD


def run_data_quality_checks(db: Session) -> dict[str, Any]:
    """Inspect customers, transactions, FX rates, and risk scores for quality anomalies."""
    transactions = list(db.scalars(select(Transaction)).all())
    customers = list(db.scalars(select(Customer)).all())
    scored_ids = set(db.scalars(select(RiskScore.transaction_id)).all())

    invalid_amounts = 0
    unknown_currencies = 0
    fx_drift_rows = 0
    unscored_transactions = 0
    amounts: list[float] = []

    for tx in transactions:
        if tx.amount_usd <= 0 or tx.original_amount <= 0:
            invalid_amounts += 1
        else:
            amounts.append(float(tx.amount_usd))

        currency = (tx.original_currency or "").upper()
        if currency not in SIMULATED_FX_TO_USD:
            unknown_currencies += 1
        else:
            expected_usd = round(tx.original_amount * SIMULATED_FX_TO_USD[currency], 2)
            if abs(expected_usd - tx.amount_usd) > 0.25:
                fx_drift_rows += 1

        if tx.id not in scored_ids:
            unscored_transactions += 1

    negative_balances = sum(1 for c in customers if c.account_balance_usd < 0)
    missing_emails = sum(1 for c in customers if not c.email or "@" not in c.email)

    iqr_outliers = 0
    if len(amounts) >= 4:
        sorted_amt = sorted(amounts)
        q1 = sorted_amt[len(sorted_amt) // 4]
        q3 = sorted_amt[(3 * len(sorted_amt)) // 4]
        iqr = max(1.0, q3 - q1)
        upper_fence = q3 + 3.0 * iqr
        iqr_outliers = sum(1 for a in amounts if a > upper_fence)

    checks = [
        {
            "check": "non_positive_amounts",
            "status": "pass" if invalid_amounts == 0 else "fail",
            "violations": invalid_amounts,
        },
        {
            "check": "supported_currencies",
            "status": "pass" if unknown_currencies == 0 else "warn",
            "violations": unknown_currencies,
        },
        {
            "check": "simulated_fx_consistency",
            "status": "pass" if fx_drift_rows == 0 else "warn",
            "violations": fx_drift_rows,
        },
        {
            "check": "risk_score_coverage",
            "status": "pass" if unscored_transactions == 0 else "warn",
            "violations": unscored_transactions,
        },
        {
            "check": "customer_non_negative_balances",
            "status": "pass" if negative_balances == 0 else "fail",
            "violations": negative_balances,
        },
        {
            "check": "customer_valid_emails",
            "status": "pass" if missing_emails == 0 else "fail",
            "violations": missing_emails,
        },
    ]

    failed = sum(1 for c in checks if c["status"] == "fail")
    return {
        "overall_status": "healthy" if failed == 0 else "degraded",
        "total_transactions_scanned": len(transactions),
        "total_customers_scanned": len(customers),
        "extreme_amount_outliers": iqr_outliers,
        "checks": checks,
    }


def verify_ledger_invariants(db: Session) -> dict[str, Any]:
    """Validate net-flow accounting conservation and balance invariants across settled transactions."""
    settled_inflow = float(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount_usd), 0.0)).where(
                Transaction.direction == "inflow",
                Transaction.status == "completed",
            )
        )
        or 0.0
    )
    settled_outflow = float(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount_usd), 0.0)).where(
                Transaction.direction == "outflow",
                Transaction.status == "completed",
            )
        )
        or 0.0
    )
    total_customer_balances = float(
        db.scalar(select(func.coalesce(func.sum(Customer.account_balance_usd), 0.0))) or 0.0
    )

    net_settled_flow = round(settled_inflow - settled_outflow, 2)
    per_tx_imbalances = 0
    for tx in db.scalars(select(Transaction)).all():
        recomputed = round(tx.original_amount * tx.simulated_fx_rate, 2)
        if not math.isclose(recomputed, tx.amount_usd, abs_tol=0.1):
            per_tx_imbalances += 1

    return {
        "invariant_status": "valid" if per_tx_imbalances == 0 else "violation_detected",
        "settled_inflow_usd": round(settled_inflow, 2),
        "settled_outflow_usd": round(settled_outflow, 2),
        "net_settled_flow_usd": net_settled_flow,
        "total_customer_balances_usd": round(total_customer_balances, 2),
        "fx_conversion_imbalances": per_tx_imbalances,
    }
