"""Transactions, CSV ingestion, suspicious queue, and multi-currency API router."""

from __future__ import annotations

from datetime import datetime

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, sessionmaker

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.common import PaginatedMeta
from app.schemas.transaction import (
    IngestionJobOut,
    MultiCurrencyAnalyticsOut,
    TransactionCreate,
    TransactionCsvImportResult,
    TransactionCursorResponse,
    TransactionListResponse,
    TransactionOut,
    TransactionStatusUpdate,
)
from app.services.batch_ingestion_service import (
    create_ingestion_job,
    execute_ingestion_job,
    get_ingestion_job,
    list_ingestion_jobs,
)
from app.services.fx_service import SIMULATED_FX_DISCLAIMER, list_supported_currencies
from app.services.idempotency_service import (
    compute_request_hash,
    lookup_idempotent_response,
    store_idempotent_response,
)
from app.services.transaction_service import (
    create_transaction,
    get_multi_currency_analytics,
    import_transactions_csv,
    list_transactions,
    list_transactions_cursor,
    serialize_transaction,
    stream_transactions_export,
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
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> TransactionOut:
    """Create a transaction, apply simulated FX conversion, and evaluate risk (idempotent when key supplied)."""
    if idempotency_key:
        req_hash = compute_request_hash(payload.model_dump(mode="json"))
        cached = lookup_idempotent_response(
            db,
            idempotency_key=idempotency_key.strip(),
            endpoint="POST:/api/v1/transactions",
            request_hash=req_hash,
        )
        if cached is not None:
            return TransactionOut(**cached)

    tx = create_transaction(db, payload, actor=actor, ip_address=get_client_ip(request))
    serialized = serialize_transaction(tx)
    if idempotency_key:
        store_idempotent_response(
            db,
            idempotency_key=idempotency_key.strip(),
            endpoint="POST:/api/v1/transactions",
            actor_id=actor.id,
            request_hash=compute_request_hash(payload.model_dump(mode="json")),
            response_status=status.HTTP_201_CREATED,
            response_body=serialized.model_dump(mode="json"),
        )
    return serialized


@router.post("/batch-jobs", response_model=IngestionJobOut, status_code=status.HTTP_202_ACCEPTED)
async def enqueue_batch_csv_job(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    """Queue an asynchronous batch CSV transaction ingestion job with progress tracking."""
    raw = await file.read()
    try:
        csv_text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="CSV file must be UTF-8 encoded.",
        ) from exc

    job = create_ingestion_job(db, filename=file.filename or "batch.csv", csv_text=csv_text, actor=actor)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=db.get_bind())
    background_tasks.add_task(
        execute_ingestion_job,
        session_factory,
        job_id=job.id,
        csv_text=csv_text,
        actor_id=actor.id,
        ip_address=get_client_ip(request),
    )
    return IngestionJobOut.model_validate(job)


@router.get("/batch-jobs", response_model=list[IngestionJobOut])
def get_batch_jobs(
    limit: int = Query(default=25, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IngestionJobOut]:
    """List recent batch CSV ingestion jobs."""
    return [IngestionJobOut.model_validate(j) for j in list_ingestion_jobs(db, limit=limit)]


@router.get("/batch-jobs/{job_code}", response_model=IngestionJobOut)
def get_batch_job_detail(
    job_code: str,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IngestionJobOut:
    """Return status and error details for a batch CSV ingestion job."""
    return IngestionJobOut.model_validate(get_ingestion_job(db, job_code))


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


@router.get("/cursor", response_model=TransactionCursorResponse)
def get_transactions_cursor(
    cursor_id: int | None = Query(default=None, gt=0),
    limit: int = Query(default=25, ge=1, le=200),
    status_filter: str | None = Query(default=None, alias="status"),
    is_suspicious: bool | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionCursorResponse:
    """Keyset cursor-paginated feed for high-volume transaction traversal."""
    rows, next_cursor, has_more = list_transactions_cursor(
        db,
        cursor_id=cursor_id,
        limit=limit,
        status_filter=status_filter,
        is_suspicious=is_suspicious,
    )
    return TransactionCursorResponse(
        items=[serialize_transaction(t) for t in rows],
        next_cursor=next_cursor,
        has_more=has_more,
        limit=limit,
    )


@router.get("/export")
def export_transactions_stream(
    export_format: str = Query(default="csv", pattern=r"^(csv|jsonl)$"),
    status_filter: str | None = Query(default=None, alias="status"),
    is_suspicious: bool | None = Query(default=None),
    _user: User = Depends(require_roles("admin", "analyst", "auditor")),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Stream CSV or JSONL exports for large transaction datasets."""
    media_type = "application/x-ndjson" if export_format == "jsonl" else "text/csv"
    ext = "jsonl" if export_format == "jsonl" else "csv"
    return StreamingResponse(
        stream_transactions_export(
            db,
            export_format=export_format,
            status_filter=status_filter,
            is_suspicious=is_suspicious,
        ),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="finsight-transactions.{ext}"'},
    )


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
