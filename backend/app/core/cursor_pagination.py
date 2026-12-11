"""Opaque URL-safe cursor encoding and decoding for keyset pagination."""

from __future__ import annotations

import base64
import json
from typing import Any


def encode_cursor(last_id: int, sort_key: str) -> str:
    """Encode pagination keyset state into a URL-safe base64 token."""
    payload = json.dumps({"id": last_id, "k": sort_key}, separators=(",", ":")).encode("utf-8")
    return base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")


def decode_cursor(token: str) -> dict[str, Any]:
    """Decode an opaque cursor token back into keyset fields."""
    if not token or not token.strip():
        raise ValueError("Cursor token must be non-empty")
    padded = token + "=" * (-len(token) % 4)
    try:
        raw = base64.urlsafe_b64decode(padded.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Invalid cursor token") from exc
    if "id" not in data or "k" not in data:
        raise ValueError("Malformed cursor payload")
    return {"id": int(data["id"]), "k": str(data["k"])}
