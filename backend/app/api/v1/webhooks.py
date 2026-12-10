"""Outbound HMAC-signed webhook subscription & delivery API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user
from app.core.permissions import require_permissions
from app.database.session import get_db
from app.models.user import User
from app.schemas.rules_webhooks import (
    WebhookDeliveryOut,
    WebhookDispatchRequest,
    WebhookSubscriptionCreatedOut,
    WebhookSubscriptionCreate,
    WebhookSubscriptionOut,
)
from app.services.webhook_service import (
    create_webhook_subscription,
    dispatch_webhook_event,
    list_webhook_deliveries,
    list_webhook_subscriptions,
)

router = APIRouter(prefix="/webhooks", tags=["Webhooks & Event Delivery"])


@router.get("", response_model=list[WebhookSubscriptionOut])
def get_webhooks(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WebhookSubscriptionOut]:
    """List registered webhook subscriptions."""
    return [WebhookSubscriptionOut.model_validate(w) for w in list_webhook_subscriptions(db)]


@router.post("", response_model=WebhookSubscriptionCreatedOut, status_code=status.HTTP_201_CREATED)
def add_webhook(
    payload: WebhookSubscriptionCreate,
    request: Request,
    actor: User = Depends(require_permissions("webhooks:manage")),
    db: Session = Depends(get_db),
) -> WebhookSubscriptionCreatedOut:
    """Register an outbound webhook endpoint and return its HMAC signing secret once."""
    row = create_webhook_subscription(
        db,
        payload=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return WebhookSubscriptionCreatedOut.model_validate(row)


@router.post("/{subscription_id}/dispatch", response_model=WebhookDeliveryOut)
def trigger_webhook_dispatch(
    subscription_id: int,
    payload: WebhookDispatchRequest,
    request: Request,
    actor: User = Depends(require_permissions("webhooks:manage")),
    db: Session = Depends(get_db),
) -> WebhookDeliveryOut:
    """Sign and dispatch (or dry-run) an outbound webhook event."""
    delivery = dispatch_webhook_event(
        db,
        subscription_id=subscription_id,
        dispatch=payload,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return WebhookDeliveryOut.model_validate(delivery)


@router.get("/{subscription_id}/deliveries", response_model=list[WebhookDeliveryOut])
def get_webhook_deliveries(
    subscription_id: int,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[WebhookDeliveryOut]:
    """List delivery logs for a webhook subscription."""
    return [
        WebhookDeliveryOut.model_validate(d)
        for d in list_webhook_deliveries(db, subscription_id)
    ]
