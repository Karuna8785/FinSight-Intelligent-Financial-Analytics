"""Pydantic schemas for authentication, user profiles, and roles."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleOut(BaseModel):
    """Public representation of a platform role."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    permissions_json: list[str]


class UserOut(BaseModel):
    """Public user profile excluding password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str
    full_name: str
    department: str
    is_active: bool
    role_name: str
    permissions: list[str]
    last_login_at: datetime | None = None
    created_at: datetime


class RegisterRequest(BaseModel):
    """Payload to register a new user account."""

    email: EmailStr
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    department: str = Field(default="Operations", max_length=100)


class LoginRequest(BaseModel):
    """Payload for email/username + password login."""

    identifier: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """JWT access token and optional rotating refresh token paired with user info."""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


class RefreshTokenRequest(BaseModel):
    """Request payload to exchange a refresh token for a rotated token pair."""

    refresh_token: str = Field(min_length=16, max_length=2048)


class LogoutRequest(BaseModel):
    """Optional refresh token or global session revocation options on logout."""

    refresh_token: str | None = None
    revoke_all: bool = False


class SessionOut(BaseModel):
    """Active refresh token session metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    jti: str
    family_id: str
    ip_address: str
    expires_at: datetime
    created_at: datetime


class ProfileUpdateRequest(BaseModel):
    """Self-service profile update payload."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    department: str | None = Field(default=None, min_length=2, max_length=100)


class ChangePasswordRequest(BaseModel):
    """Authenticated user password rotation payload."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AdminRoleUpdateRequest(BaseModel):
    """Admin payload to update a user's assigned role or active status."""

    role_name: str
    is_active: bool | None = None
