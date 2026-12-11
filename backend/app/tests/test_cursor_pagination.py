"""Tests for opaque keyset cursor encoding and decoding."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.cursor_pagination import decode_cursor, encode_cursor  # noqa: E402


def test_cursor_roundtrip_and_invalid_token() -> None:
    token = encode_cursor(1042, "2026-12-11T10:00:00Z")
    decoded = decode_cursor(token)
    assert decoded == {"id": 1042, "k": "2026-12-11T10:00:00Z"}

    with pytest.raises(ValueError, match="Invalid cursor"):
        decode_cursor("%%%not-base64%%%")
