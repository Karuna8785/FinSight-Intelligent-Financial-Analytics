"""External payment records and reconciliation result ORM models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, utcnow


class PaymentRecord(Base):
    """Simulated external payment gateway settlement record."""

    __tablename__ = "payment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_payment_id: Mapped[str] = mapped_column(
        String(80), unique=True, nullable=False, index=True
    )
    transaction_ref: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    gateway_name: Mapped[str] = mapped_column(String(80), nullable=False, default="FinPay-Sim")
    amount_usd: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="USD")
    settlement_status: Mapped[str] = mapped_column(String(30), nullable=False, default="settled")
    settled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ReconciliationResult(Base):
    """Outcome of comparing internal transactions against external payment records."""

    __tablename__ = "reconciliation_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    batch_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    transaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    payment_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("payment_records.id", ondelete="SET NULL"), nullable=True, index=True
    )
    match_status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    discrepancy_amount_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    notes: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    reconciled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
