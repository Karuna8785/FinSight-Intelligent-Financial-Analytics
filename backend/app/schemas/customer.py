"""Pydantic schemas for customer financial profiles."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.common import PaginatedMeta


class CustomerCreate(BaseModel):
    """Create a new customer profile."""

    customer_code: str | None = Field(default=None, max_length=64)
    full_name: str = Field(min_length=2, max_length=180)
    email: EmailStr
    phone: str = Field(default="", max_length=40)
    country: str = Field(default="US", min_length=2, max_length=8)
    segment: str = Field(default="retail", pattern=r"^(retail|corporate|vip|sme)$")
    kyc_status: str = Field(default="verified", pattern=r"^(verified|pending|flagged)$")
    risk_tier: str = Field(default="low", pattern=r"^(low|medium|high)$")
    account_balance_usd: float = Field(default=0.0, ge=0.0)


class CustomerUpdate(BaseModel):
    """Update mutable customer profile fields."""

    full_name: str | None = Field(default=None, min_length=2, max_length=180)
    phone: str | None = Field(default=None, max_length=40)
    country: str | None = Field(default=None, min_length=2, max_length=8)
    segment: str | None = Field(default=None, pattern=r"^(retail|corporate|vip|sme)$")
    kyc_status: str | None = Field(default=None, pattern=r"^(verified|pending|flagged)$")
    risk_tier: str | None = Field(default=None, pattern=r"^(low|medium|high)$")
    account_balance_usd: float | None = Field(default=None, ge=0.0)


class CustomerOut(BaseModel):
    """Serialized customer profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_code: str
    full_name: str
    email: str
    phone: str
    country: str
    segment: str
    kyc_status: str
    risk_tier: str
    account_balance_usd: float
    created_at: datetime
    updated_at: datetime


class CustomerListResponse(BaseModel):
    """Paginated customer directory response."""

    items: list[CustomerOut]
    meta: PaginatedMeta


class CustomerProfileSummaryOut(BaseModel):
    """Comprehensive financial activity summary for a single customer."""

    customer: CustomerOut
    total_transactions: int
    total_inflow_usd: float
    total_outflow_usd: float
    average_transaction_usd: float
    suspicious_transactions: int
    open_investigations: int
    spending_by_category: list[dict[str, Any]]
    monthly_activity: list[dict[str, Any]]
    recent_transactions: list[dict[str, Any]]
