"""ML model registry, fraud predictions, and risk scoring ORM models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, utcnow


class ModelVersion(Base):
    """Trained ML fraud detection model artifact and evaluation metrics."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    is_synthetic_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    training_samples: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    precision_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    recall_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confusion_matrix_json: Mapped[list[list[int]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    feature_importance_json: Mapped[dict[str, float]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    artifact_path: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    predictions: Mapped[list["FraudPrediction"]] = relationship(
        "FraudPrediction", back_populates="model_version"
    )


class FraudPrediction(Base):
    """Per-transaction ML fraud prediction and explanation."""

    __tablename__ = "fraud_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    fraud_probability: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    threshold_used: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    explanation_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    transaction: Mapped["Transaction"] = relationship(
        "Transaction", back_populates="fraud_predictions"
    )
    model_version: Mapped["ModelVersion | None"] = relationship(
        "ModelVersion", back_populates="predictions"
    )


class RiskScore(Base):
    """Hybrid rule + ML risk score attached to a transaction."""

    __tablename__ = "risk_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_id: Mapped[int] = mapped_column(
        ForeignKey("transactions.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    numeric_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    rule_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ml_component_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    indicators_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    transaction: Mapped["Transaction"] = relationship("Transaction", back_populates="risk_score")
