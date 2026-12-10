"""ORM models for tamper-evident audit hash chains and chargeback lifecycle tracking."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, utcnow


class AuditHashChain(Base):
    """Cryptographic SHA-256 hash chain linking append-only AuditLog entries."""

    __tablename__ = "audit_hash_chain"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_log_id: Mapped[int] = mapped_column(
        ForeignKey("audit_logs.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    prev_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ChargebackCase(Base):
    """Tracks payment disputes, representment evidence, and recovery amounts."""

    __tablename__ = "chargeback_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chargeback_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False, index=True)
    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    reason_code: Mapped[str] = mapped_column(String(64), nullable=False, default="fraudulent_transaction")
    disputed_amount_usd: Mapped[float] = mapped_column(Float, nullable=False)
    recovered_amount_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="opened", index=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
