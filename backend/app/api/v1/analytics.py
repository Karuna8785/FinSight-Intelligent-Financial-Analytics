"""Dashboard KPIs, expense pattern analysis, and cash flow forecasting API router."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.analytics import (
    CashFlowForecastOut,
    DashboardOverviewOut,
    ExpenseAnalyticsOut,
)
from app.services.analytics_service import get_expense_analytics
from app.services.dashboard_service import get_dashboard_overview
from app.services.forecasting_service import generate_cashflow_forecast

router = APIRouter(prefix="/analytics", tags=["Dashboard, Expenses & Forecasting"])


@router.get("/dashboard", response_model=DashboardOverviewOut)
def dashboard_overview(
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardOverviewOut:
    """Return DB-aggregated financial dashboard KPIs and performance series."""
    return DashboardOverviewOut(**get_dashboard_overview(db, date_from=date_from, date_to=date_to))


@router.get("/expenses", response_model=ExpenseAnalyticsOut)
def expense_patterns(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExpenseAnalyticsOut:
    """Return expense categories, monthly trends, merchants, customer spend, and anomalies."""
    return ExpenseAnalyticsOut(**get_expense_analytics(db))


@router.get("/forecast", response_model=CashFlowForecastOut)
def cashflow_forecast(
    horizon_months: int = Query(default=4, ge=1, le=12),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CashFlowForecastOut:
    """Return historical cash flow actuals and Ridge regression projections."""
    return CashFlowForecastOut(**generate_cashflow_forecast(db, horizon_months=horizon_months))
