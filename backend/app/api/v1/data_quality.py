"""Data quality, ledger invariant verification, and PII-masked export API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.core.pii import redact_customer_dict
from app.database.session import get_db
from app.models.customer import Customer
from app.models.user import User
from app.services.data_quality_service import run_data_quality_checks, verify_ledger_invariants

router = APIRouter(prefix="/data-quality", tags=["Data Quality & PII Governance"])


@router.get("/report")
def data_quality_report(
    _actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> dict:
    """Run schema, currency, FX consistency, and outlier checks across FinSight tables."""
    return run_data_quality_checks(db)


@router.get("/ledger-invariants")
def ledger_invariants(
    _actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> dict:
    """Verify inflow/outflow conservation and FX conversion invariants."""
    return verify_ledger_invariants(db)


@router.get("/customers/{customer_id}/masked")
def masked_customer_profile(
    customer_id: int,
    _actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> dict:
    """Return a PII-masked representation of a customer profile for privacy-safe analytics."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    raw = {
        "id": customer.id,
        "customer_code": customer.customer_code,
        "full_name": customer.full_name,
        "email": customer.email,
        "phone": customer.phone,
        "country": customer.country,
        "segment": customer.segment,
        "risk_tier": customer.risk_tier,
        "account_balance_usd": customer.account_balance_usd,
    }
    return redact_customer_dict(raw)
