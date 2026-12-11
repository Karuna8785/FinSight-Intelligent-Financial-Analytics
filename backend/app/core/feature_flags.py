"""Deterministic percentage rollout and tenant override feature flag evaluator."""

from __future__ import annotations

import hashlib


def evaluate_feature_flag(
    flag_name: str,
    subject_id: str,
    rollout_pct: float = 0.0,
    enabled_subjects: set[str] | None = None,
) -> bool:
    """Deterministically evaluate whether *flag_name* is enabled for *subject_id*."""
    if enabled_subjects and subject_id in enabled_subjects:
        return True
    if rollout_pct <= 0.0:
        return False
    if rollout_pct >= 100.0:
        return True

    digest = hashlib.sha256(f"{flag_name}:{subject_id}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % 10_000
    return bucket < int(rollout_pct * 100.0)
