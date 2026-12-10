"""Regulatory SAR dossiers, tamper-evident audit hash-chain verification, and chargeback API."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.services.audit_service import verify_audit_hash_chain
from app.services.compliance_service import (
    build_sar_dossier,
    create_chargeback,
    get_chargeback_analytics,
    list_chargebacks,
    update_chargeback,
)

router = APIRouter(prefix="/compliance", tags=["Compliance, SAR & Chargebacks"])


class ChargebackCreate(BaseModel):
    transaction_id: int = Field(gt=0)
    reason_code: str = Field(default="fraudulent_transaction", min_length=3, max_length=64)
    disputed_amount_usd: float | None = Field(default=None, gt=0.0)
    notes: str = Field(default="", max_length=2000)


class ChargebackUpdate(BaseModel):
    status: str | None = Field(
        default=None, pattern=r"^(opened|representment|won|lost|settled)$"
    )
    recovered_amount_usd: float | None = Field(default=None, ge=0.0)
    notes: str | None = Field(default=None, max_length=2000)


class ChargebackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chargeback_code: str
    transaction_id: int
    customer_id: int
    reason_code: str
    disputed_amount_usd: float
    recovered_amount_usd: float
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime


@router.get("/audit-chain/verify")
def verify_audit_chain(
    _actor: User = Depends(require_roles("admin", "auditor")),
    db: Session = Depends(get_db),
) -> dict:
    """Verify cryptographic SHA-256 integrity across the audit trail hash chain."""
    return verify_audit_hash_chain(db)


@router.get("/sar/{investigation_id}")
def export_sar_dossier(
    investigation_id: int,
    mask_pii: bool = Query(default=False),
    _actor: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> dict:
    """Export a structured Suspicious Activity Report (SAR) dossier for an investigation."""
    return build_sar_dossier(db, investigation_id=investigation_id, mask_pii=mask_pii)


@router.get("/chargebacks", response_model=list[ChargebackOut])
def get_chargebacks(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChargebackOut]:
    """List chargeback dispute cases."""
    return [ChargebackOut.model_validate(c) for c in list_chargebacks(db)]


@router.post("/chargebacks", response_model=ChargebackOut, status_code=status.HTTP_201_CREATED)
def open_chargeback(
    payload: ChargebackCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> ChargebackOut:
    """Open a chargeback dispute case."""
    row = create_chargeback(
        db,
        transaction_id=payload.transaction_id,
        reason_code=payload.reason_code,
        disputed_amount_usd=payload.disputed_amount_usd,
        notes=payload.notes,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ChargebackOut.model_validate(row)


@router.patch("/chargebacks/{chargeback_id}", response_model=ChargebackOut)
def patch_chargeback(
    chargeback_id: int,
    payload: ChargebackUpdate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> ChargebackOut:
    """Update chargeback representment status and recovered funds."""
    row = update_chargeback(
        db,
        chargeback_id=chargeback_id,
        status_value=payload.status,
        recovered_amount_usd=payload.recovered_amount_usd,
        notes=payload.notes,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ChargebackOut.model_validate(row)


@router.get("/chargebacks/analytics")
def chargeback_analytics(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Return chargeback dispute recovery analytics."""
    return get_chargeback_analytics(db)
