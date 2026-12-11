"""JSON structured log formatter with correlation IDs and sensitive-key masking."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any

_MASKED_KEYS = {"password", "token", "secret", "authorization", "api_key"}


def format_structured_log(
    level: str,
    message: str,
    correlation_id: str | None = None,
    extra: dict[str, Any] | None = None,
) -> str:
    """Format a structured JSON log line with redacted sensitive fields."""
    payload: dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "message": message,
        "correlation_id": correlation_id,
    }
    if extra:
        for k, v in extra.items():
            payload[k] = "***" if k.lower() in _MASKED_KEYS else v
    return json.dumps(payload, separators=(",", ":"), default=str)
