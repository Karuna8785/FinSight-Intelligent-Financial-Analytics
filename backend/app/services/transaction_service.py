"""Transaction processing engine: CRUD, CSV import, filtering, and multi-currency."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
import io
import math
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.base import utcnow
from app.models.customer import Customer
from app.models.fraud import RiskScore
from app.models.governance import Alert
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionOut, TransactionStatusUpdate
from app.services.audit_service import record_audit_event
from app.services.fx_service import SIMULATED_FX_DISCLAIMER, convert_to_usd
from app.services.risk_service import score_and_persist_transaction


def serialize_transaction(tx: Transaction) -> TransactionOut:
    """Serialize ORM Transaction including customer name and risk score."""
    return TransactionOut(
        id=tx.id,
        transaction_ref=tx.transaction_ref,
        customer_id=tx.customer_id,
        customer_name=tx.customer.full_name if tx.customer else None,
        merchant_name=tx.merchant_name,
        merchant_category=tx.merchant_category,
        channel=tx.channel,
        country=tx.country,
        original_amount=tx.original_amount,
        original_currency=tx.original_currency,
        simulated_fx_rate=tx.simulated_fx_rate,
        is_simulated_rate=tx.is_simulated_rate,
        amount_usd=tx.amount_usd,
        direction=tx.direction,
        status=tx.status,
        is_suspicious=tx.is_suspicious,
        transaction_time=tx.transaction_time,
        created_at=tx.created_at,
        risk_score=tx.risk_score,
    )


def _recent_customer_velocity(db: Session, customer_id: int) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    return int(
        db.scalar(
            select(func.count(Transaction.id)).where(
                Transaction.customer_id == customer_id,
                Transaction.transaction_time >= since,
            )
        )
        or 0
    )


def create_transaction(
    db: Session,
    payload: TransactionCreate,
    actor: User | None = None,
    ip_address: str = "127.0.0.1",
    commit: bool = True,
) -> Transaction:
    """Validate, convert simulated FX, persist, score risk, and emit alerts if high-risk."""
    customer = db.get(Customer, payload.customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer {payload.customer_id} not found.",
        )

    tx_ref = payload.transaction_ref or f"TXN-{uuid.uuid4().hex[:10].upper()}"
    if db.scalar(select(Transaction.id).where(Transaction.transaction_ref == tx_ref)) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Transaction reference '{tx_ref}' already exists.",
        )

    amount_usd, fx_rate, is_sim = convert_to_usd(payload.original_amount, payload.original_currency)
    velocity_24h = _recent_customer_velocity(db, customer.id)

    tx = Transaction(
        transaction_ref=tx_ref,
        customer_id=customer.id,
        merchant_name=payload.merchant_name.strip(),
        merchant_category=payload.merchant_category.strip().lower(),
        channel=payload.channel.lower(),
        country=payload.country.upper(),
        original_amount=round(payload.original_amount, 2),
        original_currency=payload.original_currency.upper(),
        simulated_fx_rate=fx_rate,
        is_simulated_rate=is_sim,
        amount_usd=amount_usd,
        direction=payload.direction,
        status=payload.status,
        is_suspicious=payload.status == "flagged",
        transaction_time=payload.transaction_time or utcnow(),
    )
    db.add(tx)
    db.flush()

    risk = score_and_persist_transaction(
        db,
        transaction=tx,
        customer=customer,
        recent_tx_count_24h=velocity_24h,
    )

    if risk.risk_level in {"high", "critical"} or tx.status == "flagged":
        tx.is_suspicious = True
        if tx.status == "completed" and risk.risk_level == "critical":
            tx.status = "flagged"
        db.add(
            Alert(
                transaction_id=tx.id,
                severity="critical" if risk.risk_level == "critical" else "high",
                title=f"High-risk transaction detected: {tx.transaction_ref}",
                message=(
                    f"${tx.amount_usd:,.2f} USD ({tx.original_currency}) at {tx.merchant_name} "
                    f"scored {risk.numeric_score}/100 ({risk.risk_level})."
                ),
                status="unread",
            )
        )

    record_audit_event(
        db,
        action="TRANSACTION_CREATED",
        resource_type="transaction",
        resource_id=tx.transaction_ref,
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else "system",
        details={
            "amount_usd": tx.amount_usd,
            "currency": tx.original_currency,
            "risk_score": risk.numeric_score,
            "risk_level": risk.risk_level,
            "is_suspicious": tx.is_suspicious,
        },
        ip_address=ip_address,
    )

    if commit:
        db.commit()
    else:
        db.flush()

    return (
        db.scalar(
            select(Transaction)
            .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
            .where(Transaction.id == tx.id)
        )
        or tx
    )


def list_transactions(
    db: Session,
    *,
    search: str | None = None,
    status_filter: str | None = None,
    risk_level: str | None = None,
    currency: str | None = None,
    channel: str | None = None,
    direction: str | None = None,
    is_suspicious: bool | None = None,
    customer_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    sort_by: str = "transaction_time",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Transaction], dict[str, int]]:
    """Filter, search, sort, and paginate transactions."""
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .outerjoin(RiskScore, RiskScore.transaction_id == Transaction.id)
    )
    count_stmt = select(func.count(Transaction.id)).outerjoin(
        RiskScore, RiskScore.transaction_id == Transaction.id
    )

    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Transaction.transaction_ref.ilike(pattern),
                Transaction.merchant_name.ilike(pattern),
                Transaction.merchant_category.ilike(pattern),
            )
        )
    if status_filter:
        filters.append(Transaction.status == status_filter)
    if risk_level:
        filters.append(RiskScore.risk_level == risk_level)
    if currency:
        filters.append(Transaction.original_currency == currency.upper())
    if channel:
        filters.append(Transaction.channel == channel.lower())
    if direction:
        filters.append(Transaction.direction == direction.lower())
    if is_suspicious is not None:
        filters.append(Transaction.is_suspicious == is_suspicious)
    if customer_id is not None:
        filters.append(Transaction.customer_id == customer_id)
    if date_from is not None:
        filters.append(Transaction.transaction_time >= date_from)
    if date_to is not None:
        filters.append(Transaction.transaction_time <= date_to)

    for flt in filters:
        stmt = stmt.where(flt)
        count_stmt = count_stmt.where(flt)

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    offset = (page - 1) * page_size

    sort_col_map = {
        "transaction_time": Transaction.transaction_time,
        "amount_usd": Transaction.amount_usd,
        "risk_score": RiskScore.numeric_score,
        "created_at": Transaction.created_at,
    }
    sort_col = sort_col_map.get(sort_by, Transaction.transaction_time)
    order_expr = asc(sort_col) if sort_dir.lower() == "asc" else desc(sort_col)

    rows = list(
        db.scalars(
            stmt.order_by(order_expr, desc(Transaction.id)).offset(offset).limit(page_size)
        ).all()
    )
    return rows, {"total": total, "page": page, "page_size": page_size, "total_pages": total_pages}


def update_transaction_status(
    db: Session,
    *,
    transaction_id: int,
    payload: TransactionStatusUpdate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> Transaction:
    """Update transaction status and suspicious state with audit trail."""
    tx = db.scalar(
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .where(Transaction.id == transaction_id)
    )
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    old_status = tx.status
    tx.status = payload.status
    if payload.is_suspicious is not None:
        tx.is_suspicious = payload.is_suspicious
    elif payload.status == "flagged":
        tx.is_suspicious = True

    record_audit_event(
        db,
        action="TRANSACTION_STATUS_UPDATED",
        resource_type="transaction",
        resource_id=tx.transaction_ref,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"old_status": old_status, "new_status": tx.status, "is_suspicious": tx.is_suspicious},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(tx)
    return tx


def import_transactions_csv(
    db: Session,
    *,
    csv_text: str,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> dict[str, Any]:
    """Parse and ingest a CSV batch of transactions with per-row validation."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if not reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="CSV file is empty or missing header row.",
        )

    required_cols = {"customer_id", "merchant_name", "merchant_category", "original_amount"}
    missing_cols = required_cols - {c.strip() for c in reader.fieldnames if c}
    if missing_cols:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"CSV missing required columns: {', '.join(sorted(missing_cols))}",
        )

    total_rows = 0
    imported_count = 0
    flagged_count = 0
    errors: list[dict[str, Any]] = []

    for row_num, row in enumerate(reader, start=2):
        total_rows += 1
        try:
            payload = TransactionCreate(
                transaction_ref=(row.get("transaction_ref") or "").strip() or None,
                customer_id=int(row["customer_id"]),
                merchant_name=(row["merchant_name"] or "").strip(),
                merchant_category=(row["merchant_category"] or "").strip(),
                channel=(row.get("channel") or "card").strip().lower(),
                country=(row.get("country") or "US").strip().upper(),
                original_amount=float(row["original_amount"]),
                original_currency=(row.get("original_currency") or "USD").strip().upper(),
                direction=(row.get("direction") or "outflow").strip().lower(),
                status=(row.get("status") or "completed").strip().lower(),
            )
            tx = create_transaction(db, payload, actor=actor, ip_address=ip_address, commit=False)
            imported_count += 1
            if tx.is_suspicious:
                flagged_count += 1
        except Exception as exc:
            detail = getattr(exc, "detail", str(exc))
            errors.append({"row": row_num, "error": detail})

    record_audit_event(
        db,
        action="TRANSACTIONS_CSV_IMPORTED",
        resource_type="transaction_batch",
        resource_id=f"rows:{total_rows}",
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={
            "total_rows": total_rows,
            "imported_count": imported_count,
            "failed_count": len(errors),
            "flagged_count": flagged_count,
        },
        ip_address=ip_address,
    )
    db.commit()

    return {
        "total_rows": total_rows,
        "imported_count": imported_count,
        "failed_count": len(errors),
        "flagged_count": flagged_count,
        "errors": errors[:50],
    }


def get_multi_currency_analytics(db: Session) -> dict[str, Any]:
    """Aggregate currency-wise transaction volume and simulated USD totals."""
    rows = db.execute(
        select(
            Transaction.original_currency,
            func.avg(Transaction.simulated_fx_rate),
            func.count(Transaction.id),
            func.sum(Transaction.original_amount),
            func.sum(Transaction.amount_usd),
        )
        .group_by(Transaction.original_currency)
        .order_by(desc(func.sum(Transaction.amount_usd)))
    ).all()

    suspicious_rows = dict(
        db.execute(
            select(Transaction.original_currency, func.count(Transaction.id))
            .where(Transaction.is_suspicious.is_(True))
            .group_by(Transaction.original_currency)
        ).all()
    )

    items = [
        {
            "currency": currency,
            "simulated_rate_to_usd": round(float(rate or 1.0), 4),
            "is_simulated_rate": True,
            "transaction_count": int(cnt or 0),
            "total_original_amount": round(float(orig_sum or 0.0), 2),
            "total_usd_equivalent": round(float(usd_sum or 0.0), 2),
            "suspicious_count": int(suspicious_rows.get(currency, 0)),
        }
        for currency, rate, cnt, orig_sum, usd_sum in rows
    ]

    return {
        "disclaimer": SIMULATED_FX_DISCLAIMER,
        "currencies": items,
    }


def list_transactions_cursor(
    db: Session,
    *,
    cursor_id: int | None = None,
    limit: int = 50,
    status_filter: str | None = None,
    is_suspicious: bool | None = None,
) -> tuple[list[Transaction], int | None, bool]:
    """Return descending-ID keyset-paginated transactions for high-volume feeds."""
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .order_by(desc(Transaction.id))
    )
    if cursor_id is not None:
        stmt = stmt.where(Transaction.id < cursor_id)
    if status_filter:
        stmt = stmt.where(Transaction.status == status_filter)
    if is_suspicious is not None:
        stmt = stmt.where(Transaction.is_suspicious.is_(is_suspicious))

    fetched = list(db.scalars(stmt.limit(limit + 1)).all())
    has_more = len(fetched) > limit
    items = fetched[:limit]
    next_cursor = items[-1].id if has_more and items else None
    return items, next_cursor, has_more


def stream_transactions_export(
    db: Session,
    *,
    export_format: str = "csv",
    status_filter: str | None = None,
    is_suspicious: bool | None = None,
    batch_size: int = 200,
):
    """Yield streaming CSV or JSONL chunks for large transaction exports."""
    import json as _json

    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.customer), joinedload(Transaction.risk_score))
        .order_by(desc(Transaction.id))
    )
    if status_filter:
        stmt = stmt.where(Transaction.status == status_filter)
    if is_suspicious is not None:
        stmt = stmt.where(Transaction.is_suspicious.is_(is_suspicious))

    if export_format == "csv":
        header_buf = io.StringIO()
        csv.writer(header_buf).writerow(
            [
                "id",
                "transaction_ref",
                "customer_id",
                "customer_name",
                "merchant_name",
                "merchant_category",
                "channel",
                "country",
                "original_amount",
                "original_currency",
                "amount_usd",
                "direction",
                "status",
                "is_suspicious",
                "risk_score",
                "risk_level",
                "transaction_time",
            ]
        )
        yield header_buf.getvalue()

    offset = 0
    while True:
        batch = list(db.scalars(stmt.offset(offset).limit(batch_size)).all())
        if not batch:
            break
        if export_format == "jsonl":
            for tx in batch:
                yield (
                    _json.dumps(
                        {
                            "id": tx.id,
                            "transaction_ref": tx.transaction_ref,
                            "customer_id": tx.customer_id,
                            "customer_name": tx.customer.full_name if tx.customer else None,
                            "merchant_name": tx.merchant_name,
                            "channel": tx.channel,
                            "country": tx.country,
                            "amount_usd": tx.amount_usd,
                            "original_currency": tx.original_currency,
                            "status": tx.status,
                            "is_suspicious": tx.is_suspicious,
                            "risk_score": tx.risk_score.numeric_score if tx.risk_score else None,
                            "transaction_time": tx.transaction_time.isoformat(),
                        }
                    )
                    + "\n"
                )
        else:
            chunk_buf = io.StringIO()
            writer = csv.writer(chunk_buf)
            for tx in batch:
                writer.writerow(
                    [
                        tx.id,
                        tx.transaction_ref,
                        tx.customer_id,
                        tx.customer.full_name if tx.customer else "",
                        tx.merchant_name,
                        tx.merchant_category,
                        tx.channel,
                        tx.country,
                        tx.original_amount,
                        tx.original_currency,
                        tx.amount_usd,
                        tx.direction,
                        tx.status,
                        tx.is_suspicious,
                        tx.risk_score.numeric_score if tx.risk_score else "",
                        tx.risk_score.risk_level if tx.risk_score else "",
                        tx.transaction_time.isoformat(),
                    ]
                )
            yield chunk_buf.getvalue()
        offset += batch_size
