"""HMAC-SHA256 webhook payload signing and constant-time verification."""

from __future__ import annotations

import hashlib
import hmac
import time


def sign_webhook_payload(secret: str, payload: bytes, timestamp: int | None = None) -> tuple[int, str]:
    """Sign *payload* with *secret* and *timestamp*, returning (timestamp, signature)."""
    ts = int(timestamp if timestamp is not None else time.time())
    signed_content = f"{ts}.".encode("utf-8") + payload
    digest = hmac.new(secret.encode("utf-8"), signed_content, hashlib.sha256).hexdigest()
    return ts, f"v1={digest}"


def verify_webhook_signature(
    secret: str,
    payload: bytes,
    timestamp: int,
    signature: str,
    tolerance_seconds: int = 300,
    now_ts: int | None = None,
) -> bool:
    """Verify HMAC-SHA256 webhook signature within *tolerance_seconds* replay window."""
    current = int(now_ts if now_ts is not None else time.time())
    if abs(current - timestamp) > tolerance_seconds:
        return False
    _ts, expected = sign_webhook_payload(secret, payload, timestamp=timestamp)
    return hmac.compare_digest(expected, signature)
