"""Pydantic schemas for dashboard KPIs, expense analysis, forecasting, and reconciliation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DashboardOverviewOut(BaseModel):
    """Database-aggregated KPIs and financial performance charts."""

    total_transactions: int
    total_value_usd: float
    successful_transactions: int
    failed_transactions: int
    pending_transactions: int
    suspicious_transactions: int
    fraud_detection_rate_pct: float
    total_revenue_usd: float
    total_outflow_usd: float
    net_cash_flow_usd: float
    unread_alerts: int
    open_investigations: int
    monthly_performance: list[dict[str, Any]]
    channel_breakdown: list[dict[str, Any]]
    status_breakdown: list[dict[str, Any]]


class ExpenseAnalyticsOut(BaseModel):
    """Spending categories, merchant analysis, customer behavior, and anomaly detection."""

    total_expense_usd: float
    average_expense_usd: float
    by_category: list[dict[str, Any]]
    monthly_trends: list[dict[str, Any]]
    top_merchants: list[dict[str, Any]]
    customer_spending: list[dict[str, Any]]
    unusual_patterns: list[dict[str, Any]]


class ForecastPointOut(BaseModel):
    """Single historical or predicted monthly cash flow point."""

    month: str
    inflow_usd: float
    outflow_usd: float
    net_cash_flow_usd: float
    inflow_lower_usd: float | None = None
    inflow_upper_usd: float | None = None
    is_forecast: bool


class CashFlowForecastOut(BaseModel):
    """Historical vs predictive cash flow & revenue forecast response."""

    model_type: str
    horizon_months: int
    disclaimer: str
    historical_summary: dict[str, float]
    series: list[ForecastPointOut]


class PaymentRecordCreate(BaseModel):
    """Create a simulated external payment settlement record."""

    external_payment_id: str = Field(min_length=3, max_length=80)
    transaction_ref: str = Field(min_length=3, max_length=64)
    gateway_name: str = Field(default="Stripe-Sim", max_length=80)
    amount_usd: float = Field(gt=0.0)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    settlement_status: str = Field(default="settled", pattern=r"^(settled|pending|failed)$")


class ReconciliationResultOut(BaseModel):
    """Individual reconciliation record output."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_id: str
    transaction_id: int | None
    payment_record_id: int | None
    transaction_ref: str | None = None
    external_payment_id: str | None = None
    match_status: str
    discrepancy_amount_usd: float
    notes: str
    reconciled_at: datetime


class ReconciliationRunOut(BaseModel):
    """Summary and items produced by a payment reconciliation run."""

    batch_id: str
    total_records_evaluated: int
    matched_count: int
    unmatched_transaction_count: int
    unmatched_payment_count: int
    duplicate_count: int
    amount_mismatch_count: int
    total_discrepancy_usd: float
    items: list[ReconciliationResultOut]
