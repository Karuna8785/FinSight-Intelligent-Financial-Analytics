"""Customer financial profile service."""

from __future__ import annotations

from collections import defaultdict
import math
from typing import Any
import uuid

from fastapi import HTTPException, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.investigation import Investigation
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.services.audit_service import record_audit_event


def list_customers(
    db: Session,
    *,
    search: str | None = None,
    segment: str | None = None,
    risk_tier: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Customer], dict[str, int]]:
    """List customers with search, segment/risk filters, and pagination."""
    stmt = select(Customer)
    count_stmt = select(func.count(Customer.id))

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(
            Customer.full_name.ilike(pattern),
            Customer.email.ilike(pattern),
            Customer.customer_code.ilike(pattern),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    if segment:
        stmt = stmt.where(Customer.segment == segment)
        count_stmt = count_stmt.where(Customer.segment == segment)
    if risk_tier:
        stmt = stmt.where(Customer.risk_tier == risk_tier)
        count_stmt = count_stmt.where(Customer.risk_tier == risk_tier)

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    offset = (page - 1) * page_size
    rows = list(db.scalars(stmt.order_by(Customer.id).offset(offset).limit(page_size)).all())
    return rows, {"total": total, "page": page, "page_size": page_size, "total_pages": total_pages}


def create_customer(
    db: Session, payload: CustomerCreate, actor: User, ip_address: str = "127.0.0.1"
) -> Customer:
    """Create a new customer profile."""
    existing = db.scalar(select(Customer).where(Customer.email == payload.email.lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists.",
        )

    code = payload.customer_code or f"CUST-{uuid.uuid4().hex[:8].upper()}"
    customer = Customer(
        customer_code=code,
        full_name=payload.full_name.strip(),
        email=payload.email.lower(),
        phone=payload.phone,
        country=payload.country.upper(),
        segment=payload.segment,
        kyc_status=payload.kyc_status,
        risk_tier=payload.risk_tier,
        account_balance_usd=round(payload.account_balance_usd, 2),
    )
    db.add(customer)
    db.flush()

    record_audit_event(
        db,
        action="CUSTOMER_CREATED",
        resource_type="customer",
        resource_id=str(customer.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"customer_code": customer.customer_code, "risk_tier": customer.risk_tier},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(customer)
    return customer


def update_customer(
    db: Session,
    customer_id: int,
    payload: CustomerUpdate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> Customer:
    """Update an existing customer profile."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    updates = payload.model_dump(exclude_unset=True)
    for key, val in updates.items():
        if key == "country" and isinstance(val, str):
            val = val.upper()
        setattr(customer, key, val)

    record_audit_event(
        db,
        action="CUSTOMER_UPDATED",
        resource_type="customer",
        resource_id=str(customer.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details=updates,
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(customer)
    return customer


def get_customer_summary(db: Session, customer_id: int) -> dict[str, Any]:
    """Compute customer 360 financial activity summary from persisted transactions."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    txs = list(
        db.scalars(
            select(Transaction)
            .where(Transaction.customer_id == customer_id)
            .order_by(desc(Transaction.transaction_time))
        ).all()
    )

    total_inflow = round(sum(t.amount_usd for t in txs if t.direction == "inflow"), 2)
    total_outflow = round(sum(t.amount_usd for t in txs if t.direction == "outflow"), 2)
    avg_tx = round(sum(t.amount_usd for t in txs) / len(txs), 2) if txs else 0.0
    suspicious_count = sum(1 for t in txs if t.is_suspicious)

    open_investigations = int(
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.customer_id == customer_id,
                Investigation.status.in_(["open", "in_review", "escalated"]),
            )
        )
        or 0
    )

    by_category: dict[str, float] = defaultdict(float)
    by_month: dict[str, dict[str, float]] = defaultdict(lambda: {"inflow": 0.0, "outflow": 0.0})
    for t in txs:
        if t.direction == "outflow":
            by_category[t.merchant_category] += t.amount_usd
        month_key = t.transaction_time.strftime("%Y-%m")
        by_month[month_key][t.direction] += t.amount_usd

    spending_by_category = [
        {"category": cat, "amount_usd": round(amt, 2)}
        for cat, amt in sorted(by_category.items(), key=lambda x: -x[1])
    ]
    monthly_activity = [
        {
            "month": m,
            "inflow_usd": round(vals["inflow"], 2),
            "outflow_usd": round(vals["outflow"], 2),
        }
        for m, vals in sorted(by_month.items())
    ]
    recent_transactions = [
        {
            "id": t.id,
            "transaction_ref": t.transaction_ref,
            "merchant_name": t.merchant_name,
            "merchant_category": t.merchant_category,
            "amount_usd": t.amount_usd,
            "original_currency": t.original_currency,
            "status": t.status,
            "is_suspicious": t.is_suspicious,
            "transaction_time": t.transaction_time.isoformat(),
        }
        for t in txs[:12]
    ]

    return {
        "customer": customer,
        "total_transactions": len(txs),
        "total_inflow_usd": total_inflow,
        "total_outflow_usd": total_outflow,
        "average_transaction_usd": avg_tx,
        "suspicious_transactions": suspicious_count,
        "open_investigations": open_investigations,
        "spending_by_category": spending_by_category,
        "monthly_activity": monthly_activity,
        "recent_transactions": recent_transactions,
    }
