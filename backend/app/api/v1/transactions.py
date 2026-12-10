"""Transactions, CSV ingestion, suspicious queue, and multi-currency API router."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.common import PaginatedMeta
from app.schemas.transaction import (
    MultiCurrencyAnalyticsOut,
    TransactionCreate,
    TransactionCsvImportResult,
    TransactionListResponse,
    TransactionOut,
    TransactionStatusUpdate,
)
from app.services.fx_service import SIMULATED_FX_DISCLAIMER, list_supported_currencies
from app.services.transaction_service import (
    create_transaction,
    get_multi_currency_analytics,
    import_transactions_csv,
    list_transactions,
    serialize_transaction,
    update_transaction_status,
)

router = APIRouter(prefix="/transactions", tags=["Transactions & Multi-Currency"])


@router.get("", response_model=TransactionListResponse)
def get_transactions(
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    risk_level: str | None = Query(default=None),
    currency: str | None = Query(default=None),
    channel: str | None = Query(default=None),
    direction: str | None = Query(default=None),
    is_suspicious: bool | None = Query(default=None),
    customer_id: int | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    sort_by: str = Query(default="transaction_time"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionListResponse:
    """List, search, filter, sort, and paginate transactions."""
    rows, meta = list_transactions(
        db,
        search=search,
        status_filter=status_filter,
        risk_level=risk_level,
        currency=currency,
        channel=channel,
        direction=direction,
        is_suspicious=is_suspicious,
        customer_id=customer_id,
        date_from=date_from,
        date_to=date_to,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )
    return TransactionListResponse(
        items=[serialize_transaction(t) for t in rows],
        meta=PaginatedMeta(**meta),
    )


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
def add_transaction(
    payload: TransactionCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> TransactionOut:
    """Create a transaction, apply simulated FX conversion, and evaluate risk."""
    tx = create_transaction(db, payload, actor=actor, ip_address=get_client_ip(request))
    return serialize_transaction(tx)


@router.post("/import-csv", response_model=TransactionCsvImportResult)
async def import_csv(
    request: Request,
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> TransactionCsvImportResult:
    """Bulk import and validate transactions from a CSV upload."""
    raw = await file.read()
    try:
        csv_text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="CSV file must be UTF-8 encoded.",
        ) from exc

    result = import_transactions_csv(db, csv_text=csv_text, actor=actor, ip_address=get_client_ip(request))
    return TransactionCsvImportResult(**result)


@router.get("/currencies", tags=["Multi-Currency Analytics"])
def supported_currencies(_user: User = Depends(get_current_user)) -> dict:
    """Return supported currencies and simulated conversion disclaimer."""
    return {
        "disclaimer": SIMULATED_FX_DISCLAIMER,
        "currencies": list_supported_currencies(),
    }


@router.get("/multi-currency-analytics", response_model=MultiCurrencyAnalyticsOut)
def multi_currency_analytics(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MultiCurrencyAnalyticsOut:
    """Return currency-wise volume and USD equivalents using simulated FX rates."""
    return MultiCurrencyAnalyticsOut(**get_multi_currency_analytics(db))


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction_detail(
    transaction_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionOut:
    """Retrieve a single transaction with risk score breakdown."""
    tx = db.scalar(
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .where(Transaction.id == transaction_id)
    )
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")
    return serialize_transaction(tx)


@router.patch("/{transaction_id}/status", response_model=TransactionOut)
def patch_transaction_status(
    transaction_id: int,
    payload: TransactionStatusUpdate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> TransactionOut:
    """Update transaction status or suspicious flag."""
    tx = update_transaction_status(
        db,
        transaction_id=transaction_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return serialize_transaction(tx)
