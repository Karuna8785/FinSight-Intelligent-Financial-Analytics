"""Customer financial profiles API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.common import PaginatedMeta
from app.schemas.customer import (
    CustomerCreate,
    CustomerListResponse,
    CustomerOut,
    CustomerProfileSummaryOut,
    CustomerUpdate,
)
from app.services.customer_service import (
    create_customer,
    get_customer_summary,
    list_customers,
    update_customer,
)

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", response_model=CustomerListResponse)
def get_customers(
    search: str | None = Query(default=None),
    segment: str | None = Query(default=None),
    risk_tier: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerListResponse:
    """List and filter customer profiles."""
    rows, meta = list_customers(
        db, search=search, segment=segment, risk_tier=risk_tier, page=page, page_size=page_size
    )
    return CustomerListResponse(
        items=[CustomerOut.model_validate(r) for r in rows],
        meta=PaginatedMeta(**meta),
    )


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def add_customer(
    payload: CustomerCreate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    """Create a new customer financial profile."""
    customer = create_customer(db, payload, actor=actor, ip_address=get_client_ip(request))
    return CustomerOut.model_validate(customer)


@router.get("/{customer_id}", response_model=CustomerProfileSummaryOut)
def get_customer_profile(
    customer_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CustomerProfileSummaryOut:
    """Retrieve customer profile with 360 financial activity summary."""
    data = get_customer_summary(db, customer_id)
    return CustomerProfileSummaryOut(
        customer=CustomerOut.model_validate(data["customer"]),
        total_transactions=data["total_transactions"],
        total_inflow_usd=data["total_inflow_usd"],
        total_outflow_usd=data["total_outflow_usd"],
        average_transaction_usd=data["average_transaction_usd"],
        suspicious_transactions=data["suspicious_transactions"],
        open_investigations=data["open_investigations"],
        spending_by_category=data["spending_by_category"],
        monthly_activity=data["monthly_activity"],
        recent_transactions=data["recent_transactions"],
    )


@router.patch("/{customer_id}", response_model=CustomerOut)
def edit_customer(
    customer_id: int,
    payload: CustomerUpdate,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    """Update customer profile attributes."""
    updated = update_customer(
        db, customer_id=customer_id, payload=payload, actor=actor, ip_address=get_client_ip(request)
    )
    return CustomerOut.model_validate(updated)
