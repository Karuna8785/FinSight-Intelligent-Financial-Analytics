"""Tests for JSON structured log formatter."""

from __future__ import annotations

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.structured_logging import format_structured_log  # noqa: E402


def test_structured_log_masks_sensitive_keys() -> None:
    line = format_structured_log(
        "info",
        "login_attempt",
        correlation_id="req-123",
        extra={"user": "analyst", "password": "secret", "api_key": "fs_live_99"},
    )
    parsed = json.loads(line)
    assert parsed["level"] == "INFO"
    assert parsed["correlation_id"] == "req-123"
    assert parsed["password"] == "***"
    assert parsed["api_key"] == "***"
    assert parsed["user"] == "analyst"
