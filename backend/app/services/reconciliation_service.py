"""Payment reconciliation service comparing internal transactions vs external settlements."""

from __future__ import annotations

from collections import defaultdict
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.reconciliation import PaymentRecord, ReconciliationResult
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.analytics import PaymentRecordCreate
from app.services.audit_service import record_audit_event


def create_payment_record(
    db: Session, payload: PaymentRecordCreate, actor: User, ip_address: str = "127.0.0.1"
) -> PaymentRecord:
    """Insert a simulated external payment settlement record."""
    existing = db.scalar(
        select(PaymentRecord).where(
            PaymentRecord.external_payment_id == payload.external_payment_id
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="External payment ID already exists.",
        )

    rec = PaymentRecord(
        external_payment_id=payload.external_payment_id,
        transaction_ref=payload.transaction_ref,
        gateway_name=payload.gateway_name,
        amount_usd=round(payload.amount_usd, 2),
        currency=payload.currency.upper(),
        settlement_status=payload.settlement_status,
    )
    db.add(rec)
    record_audit_event(
        db,
        action="PAYMENT_RECORD_CREATED",
        resource_type="payment_record",
        resource_id=payload.external_payment_id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"transaction_ref": payload.transaction_ref, "amount_usd": rec.amount_usd},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(rec)
    return rec


def run_reconciliation(
    db: Session, actor: User, ip_address: str = "127.0.0.1"
) -> dict[str, Any]:
    """Compare internal transactions with payment records and persist batch results."""
    batch_id = f"RECON-{uuid.uuid4().hex[:8].upper()}"

    txs = list(db.scalars(select(Transaction).order_by(Transaction.id)).all())
    payments = list(db.scalars(select(PaymentRecord).order_by(PaymentRecord.id)).all())

    tx_by_ref = {tx.transaction_ref: tx for tx in txs}
    payments_by_ref: dict[str, list[PaymentRecord]] = defaultdict(list)
    for p in payments:
        payments_by_ref[p.transaction_ref].append(p)

    results: list[tuple[ReconciliationResult, str | None, str | None]] = []
    counts = {
        "matched": 0,
        "unmatched_transaction": 0,
        "unmatched_payment": 0,
        "duplicate": 0,
        "amount_mismatch": 0,
    }
    total_discrepancy = 0.0

    # Evaluate payment records against internal transactions
    for ref, pay_list in payments_by_ref.items():
        tx = tx_by_ref.get(ref)
        if tx is None:
            for p in pay_list:
                row = ReconciliationResult(
                    batch_id=batch_id,
                    transaction_id=None,
                    payment_record_id=p.id,
                    match_status="unmatched_payment",
                    discrepancy_amount_usd=round(p.amount_usd, 2),
                    notes=f"External settlement {p.external_payment_id} has no matching internal transaction",
                )
                db.add(row)
                counts["unmatched_payment"] += 1
                total_discrepancy += p.amount_usd
                results.append((row, ref, p.external_payment_id))
            continue

        for idx, p in enumerate(pay_list):
            if idx > 0:
                row = ReconciliationResult(
                    batch_id=batch_id,
                    transaction_id=tx.id,
                    payment_record_id=p.id,
                    match_status="duplicate",
                    discrepancy_amount_usd=round(p.amount_usd, 2),
                    notes=f"Duplicate settlement {p.external_payment_id} for {tx.transaction_ref}",
                )
                db.add(row)
                counts["duplicate"] += 1
                total_discrepancy += p.amount_usd
                results.append((row, tx.transaction_ref, p.external_payment_id))
                continue

            diff = round(abs(tx.amount_usd - p.amount_usd), 2)
            if diff > 0.01:
                row = ReconciliationResult(
                    batch_id=batch_id,
                    transaction_id=tx.id,
                    payment_record_id=p.id,
                    match_status="amount_mismatch",
                    discrepancy_amount_usd=diff,
                    notes=f"Internal ${tx.amount_usd:.2f} vs Gateway ${p.amount_usd:.2f}",
                )
                db.add(row)
                counts["amount_mismatch"] += 1
                total_discrepancy += diff
                results.append((row, tx.transaction_ref, p.external_payment_id))
            else:
                row = ReconciliationResult(
                    batch_id=batch_id,
                    transaction_id=tx.id,
                    payment_record_id=p.id,
                    match_status="matched",
                    discrepancy_amount_usd=0.0,
                    notes="Exact match",
                )
                db.add(row)
                counts["matched"] += 1
                results.append((row, tx.transaction_ref, p.external_payment_id))

    # Flag recent internal completed transactions without external settlement
    for tx in txs[:120]:
        if tx.transaction_ref not in payments_by_ref and tx.status == "completed":
            row = ReconciliationResult(
                batch_id=batch_id,
                transaction_id=tx.id,
                payment_record_id=None,
                match_status="unmatched_transaction",
                discrepancy_amount_usd=round(tx.amount_usd, 2),
                notes=f"Internal transaction {tx.transaction_ref} missing external settlement",
            )
            db.add(row)
            counts["unmatched_transaction"] += 1
            total_discrepancy += tx.amount_usd
            results.append((row, tx.transaction_ref, None))

    record_audit_event(
        db,
        action="RECONCILIATION_EXECUTED",
        resource_type="reconciliation_batch",
        resource_id=batch_id,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={**counts, "total_discrepancy_usd": round(total_discrepancy, 2)},
        ip_address=ip_address,
    )
    db.commit()

    serialized_items = []
    for row, tx_ref, ext_id in results:
        db.refresh(row)
        serialized_items.append(
            {
                "id": row.id,
                "batch_id": row.batch_id,
                "transaction_id": row.transaction_id,
                "payment_record_id": row.payment_record_id,
                "transaction_ref": tx_ref,
                "external_payment_id": ext_id,
                "match_status": row.match_status,
                "discrepancy_amount_usd": row.discrepancy_amount_usd,
                "notes": row.notes,
                "reconciled_at": row.reconciled_at,
            }
        )

    return {
        "batch_id": batch_id,
        "total_records_evaluated": len(serialized_items),
        "matched_count": counts["matched"],
        "unmatched_transaction_count": counts["unmatched_transaction"],
        "unmatched_payment_count": counts["unmatched_payment"],
        "duplicate_count": counts["duplicate"],
        "amount_mismatch_count": counts["amount_mismatch"],
        "total_discrepancy_usd": round(total_discrepancy, 2),
        "items": serialized_items,
    }


def get_latest_reconciliation(db: Session) -> dict[str, Any] | None:
    """Return the most recent reconciliation batch summary and rows."""
    latest_row = db.scalar(
        select(ReconciliationResult).order_by(desc(ReconciliationResult.id)).limit(1)
    )
    if latest_row is None:
        return None

    batch_id = latest_row.batch_id
    rows = list(
        db.scalars(
            select(ReconciliationResult)
            .where(ReconciliationResult.batch_id == batch_id)
            .order_by(ReconciliationResult.id)
        ).all()
    )

    tx_ids = [r.transaction_id for r in rows if r.transaction_id is not None]
    pay_ids = [r.payment_record_id for r in rows if r.payment_record_id is not None]
    tx_refs = (
        {
            t.id: t.transaction_ref
            for t in db.scalars(select(Transaction).where(Transaction.id.in_(tx_ids))).all()
        }
        if tx_ids
        else {}
    )
    pay_ext_ids = (
        {
            p.id: p.external_payment_id
            for p in db.scalars(select(PaymentRecord).where(PaymentRecord.id.in_(pay_ids))).all()
        }
        if pay_ids
        else {}
    )

    counts = {
        "matched": 0,
        "unmatched_transaction": 0,
        "unmatched_payment": 0,
        "duplicate": 0,
        "amount_mismatch": 0,
    }
    total_discrepancy = 0.0
    items = []
    for r in rows:
        counts[r.match_status] = counts.get(r.match_status, 0) + 1
        total_discrepancy += r.discrepancy_amount_usd
        items.append(
            {
                "id": r.id,
                "batch_id": r.batch_id,
                "transaction_id": r.transaction_id,
                "payment_record_id": r.payment_record_id,
                "transaction_ref": tx_refs.get(r.transaction_id) if r.transaction_id else None,
                "external_payment_id": pay_ext_ids.get(r.payment_record_id) if r.payment_record_id else None,
                "match_status": r.match_status,
                "discrepancy_amount_usd": r.discrepancy_amount_usd,
                "notes": r.notes,
                "reconciled_at": r.reconciled_at,
            }
        )

    return {
        "batch_id": batch_id,
        "total_records_evaluated": len(items),
        "matched_count": counts["matched"],
        "unmatched_transaction_count": counts["unmatched_transaction"],
        "unmatched_payment_count": counts["unmatched_payment"],
        "duplicate_count": counts["duplicate"],
        "amount_mismatch_count": counts["amount_mismatch"],
        "total_discrepancy_usd": round(total_discrepancy, 2),
        "items": items,
    }
