"""Pydantic schemas for institutional API key management."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreate(BaseModel):
    """Input payload to create a scoped institutional API key."""

    name: str = Field(min_length=3, max_length=120)
    scopes: list[str] = Field(default_factory=lambda: ["transactions:read", "transactions:write"])
    expires_in_days: int | None = Field(default=90, ge=1, le=730)


class ApiKeyOut(BaseModel):
    """Public metadata for an API key (secret never returned after creation)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    key_prefix: str
    owner_user_id: int
    scopes_json: list[str]
    is_active: bool
    last_used_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class ApiKeyCreatedOut(ApiKeyOut):
    """One-time creation response containing the plaintext API key."""

    raw_api_key: str
