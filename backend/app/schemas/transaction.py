"""Pydantic schemas for transactions, CSV import, simulated FX, and risk scores."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginatedMeta


class RiskScoreOut(BaseModel):
    """Risk score breakdown attached to a transaction."""

    model_config = ConfigDict(from_attributes=True)

    numeric_score: float
    risk_level: str
    rule_score: float
    ml_component_score: float
    indicators_json: list[str]
    scored_at: datetime


class TransactionCreate(BaseModel):
    """Input payload for creating a financial transaction."""

    transaction_ref: str | None = Field(default=None, max_length=64)
    customer_id: int = Field(gt=0)
    merchant_name: str = Field(min_length=2, max_length=160)
    merchant_category: str = Field(min_length=2, max_length=80)
    channel: str = Field(default="card", pattern=r"^(card|wire|ach|pos|online|crypto)$")
    country: str = Field(default="US", min_length=2, max_length=8)
    original_amount: float = Field(gt=0.0, le=100_000_000.0)
    original_currency: str = Field(default="USD", min_length=3, max_length=8)
    direction: str = Field(default="outflow", pattern=r"^(inflow|outflow)$")
    status: str = Field(
        default="completed", pattern=r"^(completed|pending|failed|flagged|reversed)$"
    )
    transaction_time: datetime | None = None


class TransactionStatusUpdate(BaseModel):
    """Payload for updating transaction status or suspicious flag."""

    status: str = Field(pattern=r"^(completed|pending|failed|flagged|reversed)$")
    is_suspicious: bool | None = None


class TransactionOut(BaseModel):
    """Serialized transaction with optional customer name and risk score."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    transaction_ref: str
    customer_id: int
    customer_name: str | None = None
    merchant_name: str
    merchant_category: str
    channel: str
    country: str
    original_amount: float
    original_currency: str
    simulated_fx_rate: float
    is_simulated_rate: bool
    amount_usd: float
    direction: str
    status: str
    is_suspicious: bool
    transaction_time: datetime
    created_at: datetime
    risk_score: RiskScoreOut | None = None


class TransactionListResponse(BaseModel):
    """Paginated transaction response."""

    items: list[TransactionOut]
    meta: PaginatedMeta


class TransactionCursorResponse(BaseModel):
    """Cursor-paginated high-volume transaction feed response."""

    items: list[TransactionOut]
    next_cursor: int | None
    has_more: bool
    limit: int


class TransactionCsvImportResult(BaseModel):
    """Summary of bulk CSV transaction ingestion."""

    total_rows: int
    imported_count: int
    failed_count: int
    flagged_count: int
    errors: list[dict[str, Any]]


class IngestionJobOut(BaseModel):
    """Batch CSV ingestion job progress and summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    job_code: str
    filename: str
    status: str
    total_rows: int
    processed_rows: int
    imported_count: int
    failed_count: int
    flagged_count: int
    errors_json: list[dict[str, Any]]
    created_by_id: int | None
    created_at: datetime
    completed_at: datetime | None


class CurrencySummaryItem(BaseModel):
    """Currency-level aggregated transaction statistics."""

    currency: str
    simulated_rate_to_usd: float
    is_simulated_rate: bool
    transaction_count: int
    total_original_amount: float
    total_usd_equivalent: float
    suspicious_count: int


class MultiCurrencyAnalyticsOut(BaseModel):
    """Multi-currency analytics response with explicit simulated rate disclosure."""

    disclaimer: str
    currencies: list[CurrencySummaryItem]


class RiskDistributionOut(BaseModel):
    """Aggregated risk level counts and threshold configuration."""

    high_risk_threshold: float
    medium_risk_threshold: float
    total_scored: int
    average_score: float
    distribution: list[dict[str, Any]]
    top_indicators: list[dict[str, Any]]
