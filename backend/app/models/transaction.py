"""Financial transaction ORM model with multi-currency simulated FX fields."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, utcnow


class Transaction(Base):
    """Normalized financial transaction record."""

    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_customer_time", "customer_id", "transaction_time"),
        Index("ix_transactions_status_suspicious", "status", "is_suspicious"),
        Index("ix_transactions_currency_time", "original_currency", "transaction_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_ref: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    merchant_name: Mapped[str] = mapped_column(String(160), nullable=False)
    merchant_category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(30), nullable=False, default="card")
    country: Mapped[str] = mapped_column(String(8), nullable=False, default="US")

    original_amount: Mapped[float] = mapped_column(Float, nullable=False)
    original_currency: Mapped[str] = mapped_column(String(8), nullable=False, default="USD")
    simulated_fx_rate: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_simulated_rate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    amount_usd: Mapped[float] = mapped_column(Float, nullable=False)

    direction: Mapped[str] = mapped_column(String(20), nullable=False, default="outflow")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="completed", index=True)
    is_suspicious: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    transaction_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="transactions")
    fraud_predictions: Mapped[list["FraudPrediction"]] = relationship(
        "FraudPrediction", back_populates="transaction", cascade="all, delete-orphan"
    )
    risk_score: Mapped["RiskScore | None"] = relationship(
        "RiskScore", back_populates="transaction", uselist=False, cascade="all, delete-orphan"
    )
    alerts: Mapped[list["Alert"]] = relationship(
        "Alert", back_populates="transaction", cascade="all, delete-orphan"
    )
