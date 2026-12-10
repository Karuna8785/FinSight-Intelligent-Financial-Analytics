"""Idempotency-Key lookup and persistence service."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.operations import IdempotencyRecord


def compute_request_hash(payload: dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 digest of a JSON-serializable payload."""
    canonical = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def lookup_idempotent_response(
    db: Session,
    *,
    idempotency_key: str,
    endpoint: str,
    request_hash: str,
) -> dict[str, Any] | None:
    """Return cached response JSON if key matches payload; raise 409 if payload differs."""
    existing = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.idempotency_key == idempotency_key,
            IdempotencyRecord.endpoint == endpoint,
        )
    )
    if existing is None:
        return None
    if existing.request_hash != request_hash:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Idempotency-Key was already used with a different request payload.",
        )
    return existing.response_body_json


def store_idempotent_response(
    db: Session,
    *,
    idempotency_key: str,
    endpoint: str,
    actor_id: int | None,
    request_hash: str,
    response_status: int,
    response_body: dict[str, Any],
) -> IdempotencyRecord:
    """Persist an idempotency record for subsequent duplicate client retries."""
    record = IdempotencyRecord(
        idempotency_key=idempotency_key,
        endpoint=endpoint,
        actor_id=actor_id,
        request_hash=request_hash,
        response_status=response_status,
        response_body_json=response_body,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
