"""CIDR IP allowlist validator for privileged admin and webhook endpoints."""

from __future__ import annotations

import ipaddress


def is_ip_allowed(client_ip: str, allowed_cidrs: list[str]) -> bool:
    """Return True if *client_ip* falls inside any CIDR or IP in *allowed_cidrs*."""
    try:
        addr = ipaddress.ip_address(client_ip.strip())
    except ValueError:
        return False

    for entry in allowed_cidrs:
        try:
            network = ipaddress.ip_network(entry.strip(), strict=False)
        except ValueError:
            continue
        if addr in network:
            return True
    return False
