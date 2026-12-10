"""Append-only audit trail recording and compliance query service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.governance import AuditLog


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    actor_user_id: int | None = None,
    actor_email: str = "system",
    details: dict[str, Any] | None = None,
    ip_address: str = "127.0.0.1",
) -> AuditLog:
    """Append an immutable compliance audit log entry."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details_json=details or {},
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry


def list_audit_logs(
    db: Session,
    *,
    action: str | None = None,
    resource_type: str | None = None,
    actor_email: str | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[list[AuditLog], dict[str, int]]:
    """Query audit logs with filtering and pagination."""
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))

    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action}%"))
        count_stmt = count_stmt.where(AuditLog.action.ilike(f"%{action}%"))
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
        count_stmt = count_stmt.where(AuditLog.resource_type == resource_type)
    if actor_email:
        stmt = stmt.where(AuditLog.actor_email.ilike(f"%{actor_email}%"))
        count_stmt = count_stmt.where(AuditLog.actor_email.ilike(f"%{actor_email}%"))

    total = int(db.scalar(count_stmt) or 0)
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    offset = (page - 1) * page_size

    rows = list(
        db.scalars(
            stmt.order_by(desc(AuditLog.created_at), desc(AuditLog.id)).offset(offset).limit(page_size)
        ).all()
    )
    meta = {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
    return rows, meta


def get_audit_summary(db: Session) -> dict[str, Any]:
    """Return aggregate compliance activity statistics."""
    total_events = int(db.scalar(select(func.count(AuditLog.id))) or 0)
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    events_24h = int(
        db.scalar(select(func.count(AuditLog.id)).where(AuditLog.created_at >= since)) or 0
    )

    action_rows = db.execute(
        select(AuditLog.action, func.count(AuditLog.id).label("cnt"))
        .group_by(AuditLog.action)
        .order_by(desc("cnt"))
        .limit(8)
    ).all()
    actor_rows = db.execute(
        select(AuditLog.actor_email, func.count(AuditLog.id).label("cnt"))
        .group_by(AuditLog.actor_email)
        .order_by(desc("cnt"))
        .limit(8)
    ).all()

    return {
        "total_events": total_events,
        "events_last_24h": events_24h,
        "top_actions": [{"action": a, "count": int(c)} for a, c in action_rows],
        "top_actors": [{"actor_email": e, "count": int(c)} for e, c in actor_rows],
    }
