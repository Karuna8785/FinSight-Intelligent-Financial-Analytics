"""Shared Pydantic response schemas."""

from __future__ import annotations

from pydantic import BaseModel


class MessageResponse(BaseModel):
    """Standard status message response."""

    message: str


class PaginatedMeta(BaseModel):
    """Pagination metadata returned with list endpoints."""

    total: int
    page: int
    page_size: int
    total_pages: int
