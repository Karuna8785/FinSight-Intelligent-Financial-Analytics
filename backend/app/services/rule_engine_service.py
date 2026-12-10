"""Configurable fraud rule engine with versioning and dry-run simulation."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.rules_and_webhooks import FraudRule, FraudRuleVersion
from app.models.user import User
from app.schemas.rules_webhooks import (
    FraudRuleCreate,
    FraudRuleUpdate,
    RuleSimulationInput,
    RuleSimulationMatch,
)
from app.services.audit_service import record_audit_event


def _snapshot_rule(rule: FraudRule) -> dict:
    return {
        "rule_code": rule.rule_code,
        "name": rule.name,
        "description": rule.description,
        "rule_type": rule.rule_type,
        "threshold_value": rule.threshold_value,
        "weight_points": rule.weight_points,
        "config_json": rule.config_json,
        "is_active": rule.is_active,
        "version": rule.version,
    }


def create_fraud_rule(
    db: Session,
    *,
    payload: FraudRuleCreate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> FraudRule:
    """Create a configurable fraud rule and record version 1 snapshot."""
    existing = db.scalar(select(FraudRule).where(FraudRule.rule_code == payload.rule_code))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Fraud rule '{payload.rule_code}' already exists.",
        )

    rule = FraudRule(
        rule_code=payload.rule_code,
        name=payload.name.strip(),
        description=payload.description.strip(),
        rule_type=payload.rule_type,
        threshold_value=payload.threshold_value,
        weight_points=payload.weight_points,
        config_json=payload.config_json,
        version=1,
        is_active=payload.is_active,
        created_by_id=actor.id,
    )
    db.add(rule)
    db.flush()

    db.add(
        FraudRuleVersion(
            rule_id=rule.id,
            version=1,
            snapshot_json=_snapshot_rule(rule),
            changed_by_id=actor.id,
            change_reason="Initial rule creation",
        )
    )
    record_audit_event(
        db,
        action="FRAUD_RULE_CREATED",
        resource_type="fraud_rule",
        resource_id=rule.rule_code,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"version": 1, "rule_type": rule.rule_type},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(rule)
    return rule


def update_fraud_rule(
    db: Session,
    *,
    rule_id: int,
    payload: FraudRuleUpdate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> FraudRule:
    """Update rule parameters, increment version, and persist an immutable snapshot."""
    rule = db.get(FraudRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud rule not found.")

    if payload.name is not None:
        rule.name = payload.name.strip()
    if payload.description is not None:
        rule.description = payload.description.strip()
    if payload.threshold_value is not None:
        rule.threshold_value = payload.threshold_value
    if payload.weight_points is not None:
        rule.weight_points = payload.weight_points
    if payload.config_json is not None:
        rule.config_json = payload.config_json
    if payload.is_active is not None:
        rule.is_active = payload.is_active

    rule.version += 1
    db.add(
        FraudRuleVersion(
            rule_id=rule.id,
            version=rule.version,
            snapshot_json=_snapshot_rule(rule),
            changed_by_id=actor.id,
            change_reason=payload.change_reason,
        )
    )
    record_audit_event(
        db,
        action="FRAUD_RULE_UPDATED",
        resource_type="fraud_rule",
        resource_id=rule.rule_code,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"version": rule.version, "reason": payload.change_reason},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(rule)
    return rule


def list_fraud_rules(db: Session, active_only: bool = False) -> list[FraudRule]:
    stmt = select(FraudRule).order_by(desc(FraudRule.id))
    if active_only:
        stmt = stmt.where(FraudRule.is_active.is_(True))
    return list(db.scalars(stmt).all())


def list_rule_versions(db: Session, rule_id: int) -> list[FraudRuleVersion]:
    rule = db.get(FraudRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud rule not found.")
    return list(
        db.scalars(
            select(FraudRuleVersion)
            .where(FraudRuleVersion.rule_id == rule_id)
            .order_by(desc(FraudRuleVersion.version))
        ).all()
    )


def evaluate_rule(rule: FraudRule, sample: RuleSimulationInput) -> str | None:
    """Return trigger reason string if sample matches rule, else None."""
    if rule.rule_type == "amount_threshold":
        if sample.amount_usd >= rule.threshold_value:
            return f"Amount ${sample.amount_usd:,.2f} >= threshold ${rule.threshold_value:,.2f}"
    elif rule.rule_type == "velocity_24h":
        if sample.tx_count_24h >= int(rule.threshold_value):
            return f"24h velocity {sample.tx_count_24h} >= threshold {int(rule.threshold_value)}"
    elif rule.rule_type == "geo_mismatch":
        if sample.country.upper() != sample.customer_country.upper():
            return f"Country {sample.country.upper()} != home {sample.customer_country.upper()}"
    elif rule.rule_type == "high_risk_channel":
        flagged_channels = {
            str(c).lower() for c in rule.config_json.get("channels", ["wire", "crypto"])
        }
        if sample.channel.lower() in flagged_channels:
            return f"Channel '{sample.channel}' in high-risk list"
    elif rule.rule_type == "off_hours":
        start_h = int(rule.config_json.get("start_hour", 0))
        end_h = int(rule.config_json.get("end_hour", 5))
        if start_h <= sample.hour_of_day <= end_h:
            return f"Hour {sample.hour_of_day}:00 falls in off-hours window ({start_h}-{end_h})"
    return None


def simulate_rules(db: Session, sample: RuleSimulationInput) -> dict:
    """Dry-run evaluate all active fraud rules against a simulated payload."""
    rules = list_fraud_rules(db, active_only=True)
    matched: list[RuleSimulationMatch] = []
    total_score = 0.0

    for rule in rules:
        reason = evaluate_rule(rule, sample)
        if reason is not None:
            total_score += rule.weight_points
            matched.append(
                RuleSimulationMatch(
                    rule_code=rule.rule_code,
                    name=rule.name,
                    rule_type=rule.rule_type,
                    version=rule.version,
                    points_awarded=rule.weight_points,
                    reason=reason,
                )
            )

    capped_score = min(100.0, round(total_score, 2))
    if capped_score >= 75:
        risk_level = "critical"
    elif capped_score >= 50:
        risk_level = "high"
    elif capped_score >= 25:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "total_rules_evaluated": len(rules),
        "matched_rules": matched,
        "total_rule_score": capped_score,
        "risk_level": risk_level,
    }
