"""Payment reconciliation API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.reconciliation import PaymentRecord
from app.models.user import User
from app.schemas.analytics import PaymentRecordCreate, ReconciliationRunOut
from app.services.reconciliation_service import (
    create_payment_record,
    get_latest_reconciliation,
    run_reconciliation,
)

router = APIRouter(prefix="/reconciliation", tags=["Payment Reconciliation"])


@router.post("/run", response_model=ReconciliationRunOut)
def trigger_reconciliation(
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> ReconciliationRunOut:
    """Run reconciliation comparing internal transactions with external payment records."""
    result = run_reconciliation(db, actor=actor, ip_address=get_client_ip(request))
    return ReconciliationRunOut(**result)


@router.get("/latest", response_model=ReconciliationRunOut)
def latest_reconciliation(
    request: Request,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReconciliationRunOut:
    """Return the latest reconciliation batch (or run one if none exists yet)."""
    latest = get_latest_reconciliation(db)
    if latest is None:
        latest = run_reconciliation(db, actor=actor, ip_address=get_client_ip(request))
    return ReconciliationRunOut(**latest)


@router.get("/payments")
def list_payment_records(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List simulated external payment settlement records."""
    rows = list(db.scalars(select(PaymentRecord).order_by(desc(PaymentRecord.id)).limit(100)).all())
    return [
        {
            "id": p.id,
            "external_payment_id": p.external_payment_id,
            "transaction_ref": p.transaction_ref,
            "gateway_name": p.gateway_name,
            "amount_usd": p.amount_usd,
            "currency": p.currency,
            "settlement_status": p.settlement_status,
            "settled_at": p.settled_at.isoformat(),
        }
        for p in rows
    ]


@router.post("/payments", status_code=status.HTTP_201_CREATED)
def add_payment_record(
    payload: PaymentRecordCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> dict:
    """Add a simulated external payment settlement record for reconciliation testing."""
    rec = create_payment_record(db, payload, actor=actor, ip_address=get_client_ip(request))
    return {
        "id": rec.id,
        "external_payment_id": rec.external_payment_id,
        "transaction_ref": rec.transaction_ref,
        "amount_usd": rec.amount_usd,
        "settlement_status": rec.settlement_status,
    }
