"""Rolling-window behavioral feature extractor (1h, 24h, 7d) per customer."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any


def _to_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def compute_rolling_window_features(
    history: list[dict[str, Any]],
    reference_time: datetime,
) -> dict[str, float]:
    """Compute 1h, 24h, and 7d count, spend sum, and max amount from *history*."""
    ref = _to_utc(reference_time)
    windows = {
        "1h": ref - timedelta(hours=1),
        "24h": ref - timedelta(hours=24),
        "7d": ref - timedelta(days=7),
    }

    features: dict[str, float] = {}
    for label, start in windows.items():
        amounts = [
            float(item["amount_usd"])
            for item in history
            if start <= _to_utc(item["transaction_time"]) <= ref
        ]
        features[f"tx_count_{label}"] = float(len(amounts))
        features[f"spend_sum_{label}"] = round(sum(amounts), 2)
        features[f"max_amount_{label}"] = round(max(amounts), 2) if amounts else 0.0

    avg_7d = features["spend_sum_7d"] / 7.0 if features["tx_count_7d"] > 0 else 0.0
    features["velocity_ratio_24h_to_7d_avg"] = (
        round(features["spend_sum_24h"] / avg_7d, 4) if avg_7d > 0 else 0.0
    )
    return features
