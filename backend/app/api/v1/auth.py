"""Authentication, profile, and RBAC API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import Role, User
from app.schemas.auth import (
    AdminRoleUpdateRequest,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    RoleOut,
    TokenResponse,
    UserOut,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    admin_update_user_role,
    authenticate_user,
    change_user_password,
    register_user,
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
    """Authenticate via email or username and return a signed JWT access token."""
    token, user = authenticate_user(
        db,
        identifier=payload.identifier,
        password=payload.password,
        ip_address=get_client_ip(request),
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=token_expiry_minutes(),
        user=serialize_user(user),
    )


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
