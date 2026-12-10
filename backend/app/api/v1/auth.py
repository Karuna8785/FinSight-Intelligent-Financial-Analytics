"""Authentication, profile, and RBAC API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_bearer_token, get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import Role, User
from app.schemas.auth import (
    AdminRoleUpdateRequest,
    ChangePasswordRequest,
    LoginRequest,
    LogoutRequest,
    ProfileUpdateRequest,
    RefreshTokenRequest,
    RegisterRequest,
    RoleOut,
    SessionOut,
    TokenResponse,
    UserOut,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    admin_update_user_role,
    authenticate_user,
    change_user_password,
    list_active_sessions,
    register_user,
    revoke_session_tokens,
    rotate_refresh_token,
    serialize_user,
    token_expiry_minutes,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication & Users"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> UserOut:
    """Register a new FinSight user account with bcrypt password hashing."""
    user = register_user(db, payload, ip_address=get_client_ip(request))
    return serialize_user(user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate via email or username and return signed JWT access + refresh tokens."""
    token, refresh_token, user = authenticate_user(
        db,
        identifier=payload.identifier,
        password=payload.password,
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=token,
        refresh_token=refresh_token,
        expires_in_minutes=token_expiry_minutes(),
        user=serialize_user(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshTokenRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Exchange a valid refresh token for a rotated access + refresh token pair."""
    token, refresh_token, user = rotate_refresh_token(
        db,
        raw_refresh_token=payload.refresh_token,
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=token,
        refresh_token=refresh_token,
        expires_in_minutes=token_expiry_minutes(),
        user=serialize_user(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    payload: LogoutRequest | None = None,
    raw_token: str | None = Depends(get_bearer_token),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke current access token and matching or all refresh sessions."""
    opts = payload or LogoutRequest()
    revoked_count = revoke_session_tokens(
        db,
        user=current_user,
        raw_access_token=raw_token,
        raw_refresh_token=opts.refresh_token,
        revoke_all=opts.revoke_all,
        ip_address=get_client_ip(request),
    )
    return MessageResponse(message=f"Logged out cleanly ({revoked_count} token(s) revoked).")


@router.get("/sessions", response_model=list[SessionOut])
def active_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionOut]:
    """List active refresh token sessions for the authenticated user."""
    return [SessionOut.model_validate(s) for s in list_active_sessions(db, current_user.id)]


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's profile and permissions."""
    return serialize_user(current_user)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: ProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update authenticated user's profile fields."""
    updated = update_user_profile(db, current_user, payload, ip_address=get_client_ip(request))
    return serialize_user(updated)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Change the authenticated user's password."""
    change_user_password(db, current_user, payload, ip_address=get_client_ip(request))
    return MessageResponse(message="Password updated successfully.")


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Role]:
    """List defined RBAC roles."""
    return list(db.scalars(select(Role).order_by(Role.id)).all())


@router.get("/users", response_model=list[UserOut])
def list_users(
    _admin: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    """List platform users (restricted to admin and analyst roles)."""
    users = db.scalars(select(User).options(joinedload(User.role)).order_by(User.id)).all()
    return [serialize_user(u) for u in users]


@router.patch("/users/{user_id}/role", response_model=UserOut)
def update_user_role(
    user_id: int,
    payload: AdminRoleUpdateRequest,
    request: Request,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update a user's RBAC role or active flag (admin only)."""
    updated = admin_update_user_role(
        db,
        target_user_id=user_id,
        payload=payload,
        actor=admin,
        ip_address=get_client_ip(request),
    )
    return serialize_user(updated)
