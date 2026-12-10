"""Authentication, user profile, and RBAC management service."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
import jwt
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.database.base import utcnow
from app.models.auth_tokens import RefreshToken, RevokedToken
from app.models.user import Role, User
from app.schemas.auth import (
    AdminRoleUpdateRequest,
    ChangePasswordRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    UserOut,
)
from app.services.audit_service import record_audit_event


def serialize_user(user: User) -> UserOut:
    """Convert ORM User + Role into public UserOut schema."""
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        department=user.department,
        is_active=user.is_active,
        role_name=user.role.name if user.role else "viewer",
        permissions=list(user.role.permissions_json) if user.role else [],
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


def register_user(db: Session, payload: RegisterRequest, ip_address: str = "127.0.0.1") -> User:
    """Register a new user under the default 'viewer' role."""
    existing = db.scalar(
        select(User).where(or_(User.email == payload.email.lower(), User.username == payload.username))
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with that email or username already exists.",
        )

    viewer_role = db.scalar(select(Role).where(Role.name == "viewer"))
    if viewer_role is None:
        viewer_role = Role(
            name="viewer",
            description="Default read-only role.",
            permissions_json=["dashboard:read", "transactions:read", "reports:read"],
        )
        db.add(viewer_role)
        db.flush()

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role_id=viewer_role.id,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        action="USER_REGISTERED",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        actor_email=user.email,
        details={"username": user.username, "role": viewer_role.name},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(user)
    return db.scalar(select(User).options(joinedload(User.role)).where(User.id == user.id)) or user


def _issue_refresh_token(
    db: Session,
    *,
    user: User,
    ip_address: str,
    family_id: str | None = None,
) -> tuple[str, str]:
    raw_refresh, jti, resolved_family, expires_at = create_refresh_token(
        subject=str(user.id),
        family_id=family_id,
    )
    record = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        jti=jti,
        family_id=resolved_family,
        expires_at=expires_at,
        ip_address=ip_address,
    )
    db.add(record)
    return raw_refresh, jti


def authenticate_user(
    db: Session, identifier: str, password: str, ip_address: str = "127.0.0.1"
) -> tuple[str, str, User]:
    """Validate credentials and issue signed JWT access and rotating refresh tokens."""
    cleaned = identifier.strip()
    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(or_(User.email == cleaned.lower(), User.username == cleaned))
    )
    if user is None or not verify_password(password, user.hashed_password):
        record_audit_event(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            resource_id=cleaned,
            actor_email=cleaned,
            details={"reason": "invalid_credentials"},
            ip_address=ip_address,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    user.last_login_at = utcnow()
    token = create_access_token(
        subject=str(user.id),
        role=user.role.name,
        extra_claims={"email": user.email, "username": user.username},
    )
    refresh_token, _jti = _issue_refresh_token(db, user=user, ip_address=ip_address)
    record_audit_event(
        db,
        action="USER_LOGIN",
        resource_type="auth",
        resource_id=str(user.id),
        actor_user_id=user.id,
        actor_email=user.email,
        details={"role": user.role.name},
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(user)
    return token, refresh_token, user


def rotate_refresh_token(
    db: Session,
    *,
    raw_refresh_token: str,
    ip_address: str = "127.0.0.1",
) -> tuple[str, str, User]:
    """Rotate a valid refresh token and revoke the entire family if reuse is detected."""
    try:
        payload = decode_token(raw_refresh_token, expected_type="refresh")
        jti = str(payload.get("jti", ""))
        user_id = int(payload.get("sub", "0"))
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        ) from exc

    token_row = db.scalar(
        select(RefreshToken).where(
            RefreshToken.jti == jti,
            RefreshToken.token_hash == hash_token(raw_refresh_token),
        )
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token was not recognized.",
        )

    now = utcnow()
    if token_row.revoked_at is not None:
        # Refresh token reuse detected -> revoke every active token in this family
        family_rows = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.family_id == token_row.family_id,
                    RefreshToken.revoked_at.is_(None),
                )
            ).all()
        )
        for row in family_rows:
            row.revoked_at = now
        record_audit_event(
            db,
            action="REFRESH_REUSE_DETECTED",
            resource_type="auth",
            resource_id=str(user_id),
            actor_user_id=user_id,
            details={"family_id": token_row.family_id, "reused_jti": jti},
            ip_address=ip_address,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected; session family revoked.",
        )

    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user_id))
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or missing.",
        )

    new_refresh, new_jti = _issue_refresh_token(
        db,
        user=user,
        ip_address=ip_address,
        family_id=token_row.family_id,
    )
    token_row.revoked_at = now
    token_row.replaced_by_jti = new_jti

    new_access = create_access_token(
        subject=str(user.id),
        role=user.role.name,
        extra_claims={"email": user.email, "username": user.username},
    )
    record_audit_event(
        db,
        action="TOKEN_REFRESHED",
        resource_type="auth",
        resource_id=str(user.id),
        actor_user_id=user.id,
        actor_email=user.email,
        details={"old_jti": jti, "new_jti": new_jti},
        ip_address=ip_address,
    )
    db.commit()
    return new_access, new_refresh, user


def revoke_session_tokens(
    db: Session,
    *,
    user: User,
    raw_access_token: str | None,
    raw_refresh_token: str | None = None,
    revoke_all: bool = False,
    ip_address: str = "127.0.0.1",
) -> int:
    """Revoke the active access JWT and matching/all refresh tokens on logout."""
    now = utcnow()
    revoked_count = 0

    if raw_access_token:
        try:
            payload = decode_token(raw_access_token, expected_type="access")
            jti = payload.get("jti")
            exp_ts = payload.get("exp")
            if jti:
                existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == str(jti)))
                if existing is None:
                    exp_dt = (
                        datetime.fromtimestamp(int(exp_ts), tz=timezone.utc)
                        if exp_ts
                        else now
                    )
                    db.add(
                        RevokedToken(
                            jti=str(jti),
                            token_type="access",
                            user_id=user.id,
                            expires_at=exp_dt,
                            reason="logout",
                        )
                    )
                    revoked_count += 1
        except jwt.PyJWTError:
            pass

    if revoke_all:
        active_rows = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user.id,
                    RefreshToken.revoked_at.is_(None),
                )
            ).all()
        )
        for row in active_rows:
            row.revoked_at = now
            revoked_count += 1
    elif raw_refresh_token:
        row = db.scalar(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.token_hash == hash_token(raw_refresh_token),
                RefreshToken.revoked_at.is_(None),
            )
        )
        if row is not None:
            row.revoked_at = now
            revoked_count += 1

    record_audit_event(
        db,
        action="USER_LOGOUT",
        resource_type="auth",
        resource_id=str(user.id),
        actor_user_id=user.id,
        actor_email=user.email,
        details={"revoke_all": revoke_all, "revoked_count": revoked_count},
        ip_address=ip_address,
    )
    db.commit()
    return revoked_count


def list_active_sessions(db: Session, user_id: int) -> list[RefreshToken]:
    """Return non-revoked refresh token sessions for a user."""
    now = utcnow()
    return list(
        db.scalars(
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
            .order_by(RefreshToken.created_at.desc())
        ).all()
    )


def update_user_profile(
    db: Session, user: User, payload: ProfileUpdateRequest, ip_address: str = "127.0.0.1"
) -> User:
    """Update authenticated user's display name or department."""
    changes: dict[str, str] = {}
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changes["full_name"] = user.full_name
    if payload.department is not None:
        user.department = payload.department.strip()
        changes["department"] = user.department

    if changes:
        record_audit_event(
            db,
            action="PROFILE_UPDATED",
            resource_type="user",
            resource_id=str(user.id),
            actor_user_id=user.id,
            actor_email=user.email,
            details=changes,
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
    return user


def change_user_password(
    db: Session, user: User, payload: ChangePasswordRequest, ip_address: str = "127.0.0.1"
) -> None:
    """Rotate user password after verifying current password."""
    if not verify_password(payload.current_password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    user.hashed_password = hash_password(payload.new_password)
    record_audit_event(
        db,
        action="PASSWORD_CHANGED",
        resource_type="user",
        resource_id=str(user.id),
        actor_user_id=user.id,
        actor_email=user.email,
        details={},
        ip_address=ip_address,
    )
    db.commit()


def admin_update_user_role(
    db: Session,
    *,
    target_user_id: int,
    payload: AdminRoleUpdateRequest,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> User:
    """Allow admins to change a user's role or activation state."""
    target = db.scalar(
        select(User).options(joinedload(User.role)).where(User.id == target_user_id)
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    role = db.scalar(select(Role).where(Role.name == payload.role_name))
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown role '{payload.role_name}'.",
        )

    old_role = target.role.name if target.role else ""
    target.role_id = role.id
    if payload.is_active is not None:
        target.is_active = payload.is_active

    record_audit_event(
        db,
        action="USER_ROLE_UPDATED",
        resource_type="user",
        resource_id=str(target.id),
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={
            "old_role": old_role,
            "new_role": role.name,
            "is_active": target.is_active,
        },
        ip_address=ip_address,
    )
    db.commit()
    return db.scalar(select(User).options(joinedload(User.role)).where(User.id == target.id)) or target


def token_expiry_minutes() -> int:
    return get_settings().access_token_expire_minutes
