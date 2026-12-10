"""Service layer for creating, listing, and revoking institutional API keys."""

from __future__ import annotations

from datetime import timedelta
import secrets

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.permissions import PERMISSION_CATALOG
from app.core.security import hash_token
from app.database.base import utcnow
from app.models.api_key import ApiKey
from app.models.user import User
from app.schemas.api_key import ApiKeyCreate
from app.services.audit_service import record_audit_event


def create_api_key(
    db: Session,
    *,
    payload: ApiKeyCreate,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> tuple[ApiKey, str]:
    """Generate a high-entropy fs_live_* key, persist its SHA-256 digest, and audit."""
    invalid_scopes = [
        s for s in payload.scopes if s != "*" and not s.endswith(":*") and s not in PERMISSION_CATALOG
    ]
    if invalid_scopes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unknown permission scope(s): {', '.join(invalid_scopes)}",
        )

    raw_secret = f"fs_live_{secrets.token_urlsafe(32)}"
    prefix = raw_secret[:16]
    expires_at = (
        utcnow() + timedelta(days=payload.expires_in_days) if payload.expires_in_days else None
    )

    row = ApiKey(
        name=payload.name.strip(),
        key_prefix=prefix,
        key_hash=hash_token(raw_secret),
        owner_user_id=actor.id,
        scopes_json=list(dict.fromkeys(payload.scopes)),
        is_active=True,
        expires_at=expires_at,
    )
    db.add(row)
    db.flush()

    record_audit_event(
        db,
        action="API_KEY_CREATED",
        resource_type="api_key",
        resource_id=str(row.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"name": row.name, "key_prefix": prefix, "scopes": row.scopes_json},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return row, raw_secret


def list_api_keys(db: Session, *, actor: User) -> list[ApiKey]:
    """List API keys visible to the user (admins see all, others see their own)."""
    stmt = select(ApiKey).order_by(desc(ApiKey.id))
    if actor.role and actor.role.name != "admin":
        stmt = stmt.where(ApiKey.owner_user_id == actor.id)
    return list(db.scalars(stmt).all())


def revoke_api_key(
    db: Session,
    *,
    key_id: int,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> ApiKey:
    """Revoke an institutional API key."""
    row = db.scalar(select(ApiKey).where(ApiKey.id == key_id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found.")
    if actor.role and actor.role.name != "admin" and row.owner_user_id != actor.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You may only revoke your own API keys.",
        )

    row.is_active = False
    row.revoked_at = utcnow()
    record_audit_event(
        db,
        action="API_KEY_REVOKED",
        resource_type="api_key",
        resource_id=str(row.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={"name": row.name, "key_prefix": row.key_prefix},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(row)
    return row
