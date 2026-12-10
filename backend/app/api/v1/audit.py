"""Immutable audit trail and compliance monitoring API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.audit import AuditLogListResponse, AuditLogOut, AuditSummaryResponse
from app.schemas.common import PaginatedMeta
from app.services.audit_service import get_audit_summary, list_audit_logs

router = APIRouter(prefix="/audit-logs", tags=["Audit Trails & Compliance"])


@router.get("", response_model=AuditLogListResponse)
def get_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    actor_email: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _authorized: User = Depends(require_roles("admin", "auditor")),
    db: Session = Depends(get_db),
) -> AuditLogListResponse:
    """Query immutable compliance audit logs (admin and auditor only)."""
    rows, meta = list_audit_logs(
        db,
        action=action,
        resource_type=resource_type,
        actor_email=actor_email,
        page=page,
        page_size=page_size,
    )
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(r) for r in rows],
        meta=PaginatedMeta(**meta),
    )


@router.get("/summary", response_model=AuditSummaryResponse)
def audit_summary(
    _authorized: User = Depends(require_roles("admin", "auditor")),
    db: Session = Depends(get_db),
) -> AuditSummaryResponse:
    """Return compliance audit trail summary metrics."""
    return AuditSummaryResponse(**get_audit_summary(db))
