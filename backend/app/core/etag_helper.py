"""ETag generation and If-None-Match conditional request helper."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_etag(payload: Any) -> str:
    """Compute a weak/strong quoted SHA-256 ETag for JSON-serializable *payload*."""
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode(
        "utf-8"
    )
    digest = hashlib.sha256(serialized).hexdigest()[:32]
    return f'"{digest}"'


def is_etag_matched(if_none_match: str | None, current_etag: str) -> bool:
    """Return True if *if_none_match* header matches *current_etag* (or '*')."""
    if not if_none_match:
        return False
    candidates = [tag.strip() for tag in if_none_match.split(",")]
    return "*" in candidates or current_etag in candidates
