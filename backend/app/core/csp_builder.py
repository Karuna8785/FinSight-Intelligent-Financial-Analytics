"""Per-request Content-Security-Policy (CSP) nonce and header builder."""

from __future__ import annotations

import secrets


def generate_csp_nonce(nbytes: int = 16) -> str:
    """Generate a URL-safe cryptographic nonce for inline script/style CSP."""
    return secrets.token_urlsafe(nbytes)


def build_csp_header(nonce: str, report_uri: str | None = None) -> str:
    """Construct a strict Content-Security-Policy header string."""
    directives = [
        "default-src 'self'",
        f"script-src 'self' 'nonce-{nonce}'",
        f"style-src 'self' 'nonce-{nonce}'",
        "img-src 'self' data:",
        "object-src 'none'",
        "frame-ancestors 'none'",
    ]
    if report_uri:
        directives.append(f"report-uri {report_uri}")
    return "; ".join(directives)
