"""Pydantic schemas for webhooks and configurable fraud rules."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WebhookSubscriptionCreate(BaseModel):
    """Register an outbound webhook endpoint."""

    name: str = Field(min_length=3, max_length=120)
    target_url: str = Field(min_length=8, max_length=500, pattern=r"^https?://.+")
    event_types: list[str] = Field(
        default_factory=lambda: ["transaction.flagged", "alert.created"]
    )


class WebhookSubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    target_url: str
    event_types_json: list[str]
    is_active: bool
    created_at: datetime


class WebhookSubscriptionCreatedOut(WebhookSubscriptionOut):
    """Creation response revealing the generated HMAC signing secret once."""

    secret: str


class WebhookDispatchRequest(BaseModel):
    """Trigger a signed test or custom event dispatch."""

    event_type: str = Field(default="transaction.flagged", min_length=3, max_length=80)
    payload: dict[str, Any] = Field(default_factory=dict)
    deliver_live: bool = False


class WebhookDeliveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subscription_id: int
    event_type: str
    payload_json: dict[str, Any]
    signature_header: str
    delivery_status: str
    http_status: int | None
    response_excerpt: str
    delivered_at: datetime


class FraudRuleCreate(BaseModel):
    """Create a configurable fraud engine rule."""

    rule_code: str = Field(min_length=3, max_length=64, pattern=r"^[A-Z0-9_]+$")
    name: str = Field(min_length=3, max_length=140)
    description: str = Field(default="", max_length=1000)
    rule_type: str = Field(
        pattern=r"^(amount_threshold|velocity_24h|geo_mismatch|high_risk_channel|off_hours)$"
    )
    threshold_value: float = Field(default=0.0, ge=0.0)
    weight_points: float = Field(default=20.0, ge=1.0, le=100.0)
    config_json: dict[str, Any] = Field(default_factory=dict)
    is_active: bool = True


class FraudRuleUpdate(BaseModel):
    """Update a fraud rule and emit a new FraudRuleVersion snapshot."""

    name: str | None = Field(default=None, min_length=3, max_length=140)
    description: str | None = Field(default=None, max_length=1000)
    threshold_value: float | None = Field(default=None, ge=0.0)
    weight_points: float | None = Field(default=None, ge=1.0, le=100.0)
    config_json: dict[str, Any] | None = None
    is_active: bool | None = None
    change_reason: str = Field(default="Rule parameter tuning", max_length=255)


class FraudRuleVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_id: int
    version: int
    snapshot_json: dict[str, Any]
    change_reason: str
    created_at: datetime


class FraudRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rule_code: str
    name: str
    description: str
    rule_type: str
    threshold_value: float
    weight_points: float
    config_json: dict[str, Any]
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class RuleSimulationInput(BaseModel):
    """Dry-run transaction attributes for simulating configurable fraud rules."""

    amount_usd: float = Field(gt=0.0)
    tx_count_24h: int = Field(default=1, ge=0)
    country: str = Field(default="US", min_length=2, max_length=8)
    customer_country: str = Field(default="US", min_length=2, max_length=8)
    channel: str = Field(default="card")
    hour_of_day: int = Field(default=14, ge=0, le=23)


class RuleSimulationMatch(BaseModel):
    rule_code: str
    name: str
    rule_type: str
    version: int
    points_awarded: float
    reason: str


class RuleSimulationOut(BaseModel):
    total_rules_evaluated: int
    matched_rules: list[RuleSimulationMatch]
    total_rule_score: float
    risk_level: str
