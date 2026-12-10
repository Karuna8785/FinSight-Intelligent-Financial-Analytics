"""Financial risk scoring & suspicious monitoring API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.fraud import RiskScore
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.common import PaginatedMeta
from app.schemas.transaction import RiskDistributionOut, TransactionListResponse
from app.services.risk_service import get_risk_distribution
from app.services.transaction_service import serialize_transaction

router = APIRouter(prefix="/risk", tags=["Risk Scoring & Suspicious Monitoring"])


@router.get("/distribution", response_model=RiskDistributionOut)
def risk_distribution(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RiskDistributionOut:
    """Return distribution of low, medium, high, and critical risk scores."""
    return RiskDistributionOut(**get_risk_distribution(db))


@router.get("/suspicious", response_model=TransactionListResponse)
def suspicious_queue(
    min_score: float = Query(default=65.0, ge=0.0, le=100.0),
    risk_level: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionListResponse:
    """Return suspicious or threshold-exceeding transactions for monitoring."""
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .join(RiskScore, RiskScore.transaction_id == Transaction.id)
        .where((Transaction.is_suspicious.is_(True)) | (RiskScore.numeric_score >= min_score))
    )
    if risk_level:
        stmt = stmt.where(RiskScore.risk_level == risk_level)

    all_rows = list(db.scalars(stmt.order_by(desc(RiskScore.numeric_score), desc(Transaction.id))).all())
    total = len(all_rows)
    total_pages = max(1, (total + page_size - 1) // page_size)
    offset = (page - 1) * page_size
    page_rows = all_rows[offset : offset + page_size]

    return TransactionListResponse(
        items=[serialize_transaction(t) for t in page_rows],
        meta=PaginatedMeta(total=total, page=page, page_size=page_size, total_pages=total_pages),
    )
