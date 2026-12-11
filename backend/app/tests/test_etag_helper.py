"""Tests for ETag generation and conditional matching."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.etag_helper import compute_etag, is_etag_matched  # noqa: E402


def test_etag_determinism_and_if_none_match() -> None:
    etag_a = compute_etag({"b": 2, "a": 1})
    etag_b = compute_etag({"a": 1, "b": 2})
    assert etag_a == etag_b
    assert is_etag_matched(etag_a, etag_b) is True
    assert is_etag_matched("*", etag_b) is True
    assert is_etag_matched('"deadbeef"', etag_b) is False
