"""Tests for CSP nonce and header builder."""

from __future__ import annotations

from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.csp_builder import build_csp_header, generate_csp_nonce  # noqa: E402


def test_csp_nonce_and_header_directives() -> None:
    nonce = generate_csp_nonce()
    assert len(nonce) >= 16
    header = build_csp_header(nonce, report_uri="/api/v1/csp-report")
    assert f"script-src 'self' 'nonce-{nonce}'" in header
    assert "frame-ancestors 'none'" in header
    assert "report-uri /api/v1/csp-report" in header
