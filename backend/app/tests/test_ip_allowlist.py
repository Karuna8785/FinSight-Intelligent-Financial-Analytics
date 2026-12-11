"""Tests for CIDR IP allowlist validator."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.ip_allowlist import is_ip_allowed  # noqa: E402


def test_is_ip_allowed_cidr_and_invalid() -> None:
    cidrs = ["10.0.0.0/8", "192.168.1.50/32"]
    assert is_ip_allowed("10.24.1.9", cidrs) is True
    assert is_ip_allowed("192.168.1.50", cidrs) is True
    assert is_ip_allowed("172.16.0.1", cidrs) is False
    assert is_ip_allowed("not-an-ip", cidrs) is False
