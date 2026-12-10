"""Outbound webhook subscription, HMAC-SHA256 signing, and delivery service."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from fastapi import HTTPException, status
import httpx
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.models.rules_and_webhooks import WebhookDelivery, WebhookSubscription
from app.models.user import User
from app.schemas.rules_webhooks import WebhookDispatchRequest, WebhookSubscriptionCreate
from app.services.audit_service import record_audit_event


def sign_webhook_payload(secret: str, timestamp: int, payload_bytes: bytes) -> str:
    """Produce Stripe-style `t=<ts>,v1=<hmac_sha256>` signature header."""
    signed_message = f"{timestamp}.".encode("utf-8") + payload_bytes
    digest = hmac.new(secret.encode("utf-8"), signed_message, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def verify_webhook_signature(
    secret: str,
    signature_header: str,
    payload_bytes: bytes,
) -> bool:
    """Verify HMAC-SHA256 webhook signature using constant-time comparison."""
    parts: dict[str, str] = {}
    for segment in signature_header.split(","):
        if "=" in segment:
            k, v = segment.split("=", 1)
            parts[k.strip()] = v.strip()

    ts_str = parts.get("t")
    sig_hex = parts.get("v1")
    if not ts_str or not sig_hex or not ts_str.isdigit():
        return False

    expected = sign_webhook_payload(secret, int(ts_str), payload_bytes)
    expected_hex = expected.split("v1=", 1)[1]
    return hmac.compare_digest(expected_hex, sig_hex)


def create_webhook_subscription(
    db: Session,
    *,
    payload: WebhookSubscriptionCreate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> WebhookSubscription:
    """Create a webhook subscription with a freshly generated signing secret."""
    row = WebhookSubscription(
        name=payload.name.strip(),
        target_url=payload.target_url.strip(),
        secret=f"whsec_{secrets.token_urlsafe(24)}",
        event_types_json=list(dict.fromkeys(payload.event_types)),
        is_active=True,
        created_by_id=actor.id,
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        action="WEBHOOK_SUBSCRIPTION_CREATED",
        resource_type="webhook",
        resource_id=str(row.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"name": row.name, "target_url": row.target_url, "events": row.event_types_json},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return row


def list_webhook_subscriptions(db: Session) -> list[WebhookSubscription]:
    return list(db.scalars(select(WebhookSubscription).order_by(desc(WebhookSubscription.id))).all())


def dispatch_webhook_event(
    db: Session,
    *,
    subscription_id: int,
    dispatch: WebhookDispatchRequest,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> WebhookDelivery:
    """Sign and record (or live-deliver) a webhook event to the target subscription."""
    sub = db.get(WebhookSubscription, subscription_id)
    if sub is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Webhook subscription not found.",
        )

    envelope: dict[str, Any] = {
        "event_type": dispatch.event_type,
        "subscription_id": sub.id,
        "data": dispatch.payload,
    }
    body_bytes = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
    sig_header = sign_webhook_payload(sub.secret, int(time.time()), body_bytes)

    delivery_status = "simulated"
    http_status: int | None = None
    excerpt = "Dry-run signed payload persisted without external network call."

    if dispatch.deliver_live:
        try:
            with httpx.Client(timeout=5.0) as client:
                resp = client.post(
                    sub.target_url,
                    content=body_bytes,
                    headers={
                        "Content-Type": "application/json",
                        "X-FinSight-Event": dispatch.event_type,
                        "X-FinSight-Signature": sig_header,
                    },
                )
            http_status = resp.status_code
            delivery_status = "delivered" if 200 <= resp.status_code < 300 else "failed"
            excerpt = resp.text[:400]
        except httpx.HTTPError as exc:
            delivery_status = "failed"
            excerpt = str(exc)[:400]

    delivery = WebhookDelivery(
        subscription_id=sub.id,
        event_type=dispatch.event_type,
        payload_json=envelope,
        signature_header=sig_header,
        delivery_status=delivery_status,
        http_status=http_status,
        response_excerpt=excerpt,
    )
    db.add(delivery)
    record_audit_event(
        db,
        action="WEBHOOK_DISPATCHED",
        resource_type="webhook",
        resource_id=str(sub.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"event_type": dispatch.event_type, "status": delivery_status},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(delivery)
    return delivery


def list_webhook_deliveries(db: Session, subscription_id: int) -> list[WebhookDelivery]:
    return list(
        db.scalars(
            select(WebhookDelivery)
            .where(WebhookDelivery.subscription_id == subscription_id)
            .order_by(desc(WebhookDelivery.id))
            .limit(50)
        ).all()
    )
