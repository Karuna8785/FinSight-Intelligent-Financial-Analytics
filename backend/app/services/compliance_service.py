"""Regulatory SAR export and chargeback lifecycle service."""

from __future__ import annotations

from collections import defaultdict
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.core.pii import redact_customer_dict
from app.models.compliance import ChargebackCase
from app.models.customer import Customer
from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.models.user import User
from app.services.audit_service import record_audit_event


def build_sar_dossier(
    db: Session,
    *,
    investigation_id: int,
    mask_pii: bool = False,
) -> dict[str, Any]:
    """Build a structured Suspicious Activity Report (SAR) filing dossier for an investigation."""
    case = db.scalar(
        select(Investigation)
        .options(joinedload(Investigation.notes))
        .where(Investigation.id == investigation_id)
    )
    if case is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation case not found.",
        )

    tx = db.scalar(
        select(Transaction)
        .options(joinedload(Transaction.risk_score))
        .where(Transaction.id == case.transaction_id)
    )
    customer = db.get(Customer, case.customer_id)

    subject_info: dict[str, Any] = {}
    if customer is not None:
        raw_cust = {
            "customer_id": customer.id,
            "customer_code": customer.customer_code,
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "country": customer.country,
            "segment": customer.segment,
            "kyc_status": customer.kyc_status,
            "risk_tier": customer.risk_tier,
        }
        subject_info = redact_customer_dict(raw_cust) if mask_pii else raw_cust

    return {
        "sar_schema_version": "FinSight-SAR-1.0",
        "filing_institution": "FinSight Financial Intelligence Platform",
        "case_reference": case.case_number,
        "case_status": case.status,
        "priority": case.priority,
        "title": case.title,
        "resolution_summary": case.resolution_summary,
        "subject": subject_info,
        "suspicious_activity": {
            "transaction_id": tx.id if tx else case.transaction_id,
            "transaction_ref": tx.transaction_ref if tx else None,
            "amount_usd": tx.amount_usd if tx else 0.0,
            "original_amount": tx.original_amount if tx else 0.0,
            "original_currency": tx.original_currency if tx else "USD",
            "channel": tx.channel if tx else None,
            "country": tx.country if tx else None,
            "merchant_name": tx.merchant_name if tx else None,
            "transaction_time": tx.transaction_time.isoformat() if tx else None,
            "risk_score": tx.risk_score.numeric_score if (tx and tx.risk_score) else None,
            "risk_indicators": tx.risk_score.indicators_json if (tx and tx.risk_score) else [],
        },
        "analyst_narrative": [
            {
                "note_id": n.id,
                "note_text": n.note_text,
                "evidence_ref": n.evidence_ref,
                "created_at": n.created_at.isoformat(),
            }
            for n in case.notes
        ],
    }


def create_chargeback(
    db: Session,
    *,
    transaction_id: int,
    reason_code: str,
    disputed_amount_usd: float | None,
    notes: str,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> ChargebackCase:
    """Open a chargeback dispute case tied to a persisted transaction."""
    tx = db.get(Transaction, transaction_id)
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    amount = round(float(disputed_amount_usd or tx.amount_usd), 2)
    row = ChargebackCase(
        chargeback_code=f"CB-{uuid.uuid4().hex[:8].upper()}",
        transaction_id=tx.id,
        customer_id=tx.customer_id,
        reason_code=reason_code.strip(),
        disputed_amount_usd=amount,
        recovered_amount_usd=0.0,
        status="opened",
        notes=notes.strip(),
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        action="CHARGEBACK_OPENED",
        resource_type="chargeback",
        resource_id=row.chargeback_code,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"transaction_id": tx.id, "disputed_amount_usd": amount, "reason_code": reason_code},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return row


def update_chargeback(
    db: Session,
    *,
    chargeback_id: int,
    status_value: str | None,
    recovered_amount_usd: float | None,
    notes: str | None,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> ChargebackCase:
    """Advance chargeback representment workflow and update recovered funds."""
    row = db.get(ChargebackCase, chargeback_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chargeback not found.")

    if status_value is not None:
        row.status = status_value
    if recovered_amount_usd is not None:
        row.recovered_amount_usd = round(min(row.disputed_amount_usd, max(0.0, recovered_amount_usd)), 2)
    if notes is not None:
        row.notes = notes.strip()

    record_audit_event(
        db,
        action="CHARGEBACK_UPDATED",
        resource_type="chargeback",
        resource_id=row.chargeback_code,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"status": row.status, "recovered_amount_usd": row.recovered_amount_usd},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return row


def list_chargebacks(db: Session) -> list[ChargebackCase]:
    return list(db.scalars(select(ChargebackCase).order_by(desc(ChargebackCase.id))).all())


def get_chargeback_analytics(db: Session) -> dict[str, Any]:
    """Compute chargeback volume, recovery rate, and reason-code breakdown."""
    rows = list_chargebacks(db)
    total_disputed = round(sum(r.disputed_amount_usd for r in rows), 2)
    total_recovered = round(sum(r.recovered_amount_usd for r in rows), 2)
    recovery_rate = round((total_recovered / total_disputed) * 100.0, 2) if total_disputed > 0 else 0.0

    by_status: dict[str, int] = defaultdict(int)
    by_reason: dict[str, float] = defaultdict(float)
    for row in rows:
        by_status[row.status] += 1
        by_reason[row.reason_code] = round(by_reason[row.reason_code] + row.disputed_amount_usd, 2)

    return {
        "total_cases": len(rows),
        "total_disputed_usd": total_disputed,
        "total_recovered_usd": total_recovered,
        "recovery_rate_pct": recovery_rate,
        "by_status": dict(by_status),
        "by_reason_usd": dict(by_reason),
    }
