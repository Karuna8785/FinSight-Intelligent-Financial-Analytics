"""Pydantic schemas for AI/ML fraud detection, explanations, and model evaluation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AdhocFraudPredictRequest(BaseModel):
    """Input payload for interactive what-if ML fraud scoring."""

    amount_usd: float = Field(gt=0.0, le=100_000_000.0)
    customer_avg_amount_usd: float = Field(default=850.0, gt=0.0)
    hour_of_day: int = Field(default=12, ge=0, le=23)
    channel: str = Field(default="card", pattern=r"^(card|wire|ach|pos|online|crypto)$")
    merchant_category: str = Field(default="saas", min_length=2, max_length=80)
    country: str = Field(default="US", min_length=2, max_length=8)
    customer_country: str = Field(default="US", min_length=2, max_length=8)
    customer_risk_tier: str = Field(default="low", pattern=r"^(low|medium|high)$")
    customer_tx_velocity_24h: int = Field(default=1, ge=0, le=500)
    original_currency: str = Field(default="USD", min_length=3, max_length=8)
    threshold: float = Field(default=0.5, ge=0.05, le=0.95)


class FraudDriverItem(BaseModel):
    """Feature-level driver explaining a model prediction."""

    feature: str
    label: str
    value: float
    importance: float
    impact_score: float


class FraudPredictionOut(BaseModel):
    """Result of scoring a transaction with the ML fraud model."""

    model_config = ConfigDict(from_attributes=True)

    transaction_id: int | None = None
    transaction_ref: str | None = None
    model_version_tag: str
    algorithm: str
    fraud_probability: float
    risk_score: float
    risk_level: str
    predicted_label: str
    threshold_used: float
    top_drivers: list[FraudDriverItem]
    disclaimer: str
    predicted_at: datetime


class ModelComparisonItem(BaseModel):
    """Evaluation metrics for a candidate ML classifier."""

    algorithm: str
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    confusion_matrix: list[list[int]]
    threshold: float


class ModelMetricsOut(BaseModel):
    """Active ML model evaluation report and comparison."""

    model_name: str
    version_tag: str
    algorithm: str
    is_synthetic_data: bool
    disclaimer: str
    training_samples: int
    test_samples: int
    fraud_rate_pct: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    confusion_matrix: list[list[int]]
    feature_importance: dict[str, float]
    comparison: list[ModelComparisonItem]
    trained_at: str


class TrainModelRequest(BaseModel):
    """Optional parameters for triggering ML training."""

    samples: int = Field(default=4000, ge=500, le=50000)
    seed: int = Field(default=42, ge=1, le=99999)
