"""Customer financial profile ORM model."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, utcnow


class Customer(Base):
    """Customer profile linked to transactions, risk tiers, and investigations."""

    __tablename__ = "customers"
    __table_args__ = (Index("ix_customers_segment_risk", "segment", "risk_tier"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(180), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    country: Mapped[str] = mapped_column(String(8), nullable=False, default="US")
    segment: Mapped[str] = mapped_column(String(40), nullable=False, default="retail")
    kyc_status: Mapped[str] = mapped_column(String(30), nullable=False, default="verified")
    risk_tier: Mapped[str] = mapped_column(String(20), nullable=False, default="low", index=True)
    account_balance_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    transactions: Mapped[list["Transaction"]] = relationship(
        "Transaction", back_populates="customer", cascade="all, delete-orphan"
    )
    investigations: Mapped[list["Investigation"]] = relationship(
        "Investigation", back_populates="customer"
    )
