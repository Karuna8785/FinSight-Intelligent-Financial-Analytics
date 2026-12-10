"""Pydantic schemas for immutable audit trail logs."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.schemas.common import PaginatedMeta


class AuditLogOut(BaseModel):
    """Serialized audit trail record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: int | None
    actor_email: str
    action: str
    resource_type: str
    resource_id: str
    details_json: dict[str, Any]
    ip_address: str
    created_at: datetime


class AuditLogListResponse(BaseModel):
    """Paginated audit log list response."""

    items: list[AuditLogOut]
    meta: PaginatedMeta


class AuditSummaryResponse(BaseModel):
    """Summary metrics for compliance monitoring."""

    total_events: int
    events_last_24h: int
    top_actions: list[dict[str, Any]]
    top_actors: list[dict[str, Any]]
