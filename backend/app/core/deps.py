"""FastAPI dependencies for JWT + API Key authentication, RBAC, and IP extraction."""

from __future__ import annotations

from collections.abc import Callable
from datetime import timezone

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.security import decode_access_token, hash_token
from app.database.base import utcnow
from app.database.session import get_db
from app.models.api_key import ApiKey
from app.models.auth_tokens import RevokedToken
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str | None:
    """Return raw Bearer token string if provided."""
    if credentials is None or not credentials.credentials:
        return None
    return credentials.credentials


def get_client_ip(request: Request) -> str:
    """Extract client IP address safely."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "127.0.0.1"


def _resolve_api_key_user(db: Session, request: Request, raw_api_key: str) -> User:
    key_row = db.scalar(select(ApiKey).where(ApiKey.key_hash == hash_token(raw_api_key)))
    if key_row is None or not key_row.is_active or key_row.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key.",
        )

    now = utcnow()
    if key_row.expires_at is not None:
        exp = key_row.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= now:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="API key has expired.",
            )

    owner = db.scalar(
        select(User).options(joinedload(User.role)).where(User.id == key_row.owner_user_id)
    )
    if owner is None or not owner.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key owner is inactive or missing.",
        )

    key_row.last_used_at = now
    db.commit()
    request.state.api_key_scopes = list(key_row.scopes_json or [])
    request.state.api_key_id = key_row.id
    return owner


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> User:
    """Resolve authenticated user via Bearer JWT or institutional X-API-Key."""
    if credentials is not None and credentials.credentials:
        try:
            payload = decode_access_token(credentials.credentials)
            user_id = int(payload.get("sub", "0"))
        except (jwt.PyJWTError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
            ) from exc

        jti = payload.get("jti")
        if jti:
            revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == str(jti)))
            if revoked is not None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authentication token has been revoked.",
                )

        user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user_id))
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated user no longer exists or is inactive.",
            )
        return user

    if x_api_key:
        return _resolve_api_key_user(db, request, x_api_key.strip())

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication credentials were not provided.",
    )


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Build a FastAPI dependency enforcing role-based access control."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        role_name = current_user.role.name if current_user.role else ""
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role_name}' is not authorized for this operation.",
            )
        return current_user

    return _checker
