"""Canonical JSON request-body SHA-256 fingerprint generator for idempotency."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def compute_request_fingerprint(method: str, path: str, body: Any) -> str:
    """Compute a deterministic SHA-256 fingerprint for an API write request."""
    canonical_body = json.dumps(body, sort_keys=True, separators=(",", ":"), default=str)
    raw = f"{method.strip().upper()}:{path.strip()}:{canonical_body}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()
