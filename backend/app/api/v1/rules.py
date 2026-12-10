"""Configurable fraud rule engine, versioning, and simulation API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user
from app.core.permissions import require_permissions
from app.database.session import get_db
from app.models.user import User
from app.schemas.rules_webhooks import (
    FraudRuleCreate,
    FraudRuleOut,
    FraudRuleUpdate,
    FraudRuleVersionOut,
    RuleSimulationInput,
    RuleSimulationOut,
)
from app.services.rule_engine_service import (
    create_fraud_rule,
    list_fraud_rules,
    list_rule_versions,
    simulate_rules,
    update_fraud_rule,
)

router = APIRouter(prefix="/rules", tags=["Configurable Fraud Rule Engine"])


@router.get("", response_model=list[FraudRuleOut])
def get_rules(
    active_only: bool = Query(default=False),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FraudRuleOut]:
    """List configurable fraud rules."""
    return [FraudRuleOut.model_validate(r) for r in list_fraud_rules(db, active_only=active_only)]


@router.post("", response_model=FraudRuleOut, status_code=status.HTTP_201_CREATED)
def add_rule(
    payload: FraudRuleCreate,
    request: Request,
    actor: User = Depends(require_permissions("rules:manage")),
    db: Session = Depends(get_db),
) -> FraudRuleOut:
    """Create a configurable fraud rule with initial v1 snapshot."""
    rule = create_fraud_rule(db, payload=payload, actor=actor, ip_address=get_client_ip(request))
    return FraudRuleOut.model_validate(rule)


@router.patch("/{rule_id}", response_model=FraudRuleOut)
def patch_rule(
    rule_id: int,
    payload: FraudRuleUpdate,
    request: Request,
    actor: User = Depends(require_permissions("rules:manage")),
    db: Session = Depends(get_db),
) -> FraudRuleOut:
    """Update a fraud rule and emit a new immutable version snapshot."""
    rule = update_fraud_rule(
        db,
        rule_id=rule_id,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return FraudRuleOut.model_validate(rule)


@router.get("/{rule_id}/versions", response_model=list[FraudRuleVersionOut])
def get_rule_versions(
    rule_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FraudRuleVersionOut]:
    """Retrieve immutable version history for a fraud rule."""
    return [FraudRuleVersionOut.model_validate(v) for v in list_rule_versions(db, rule_id)]


@router.post("/simulate", response_model=RuleSimulationOut)
def dry_run_rules(
    payload: RuleSimulationInput,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RuleSimulationOut:
    """Dry-run evaluate all active fraud rules against a simulated transaction."""
    return RuleSimulationOut(**simulate_rules(db, payload))
