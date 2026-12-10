"""Shared feature engineering and preprocessing for FinSight fraud detection."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

HIGH_RISK_CHANNELS = {"crypto", "wire"}
ELEVATED_CHANNELS = {"online"}
HIGH_RISK_CATEGORIES = {"crypto_exchange", "luxury_retail", "gambling", "wire_transfer"}
HIGH_RISK_COUNTRIES = {"NG", "RU", "KP", "IR", "VE"}
ELEVATED_COUNTRIES = {"AE", "SG", "KY", "PA"}
HIGH_RISK_TIERS = {"high": 2, "medium": 1, "low": 0}

FEATURE_COLUMNS = [
    "log_amount_usd",
    "amount_to_customer_avg_ratio",
    "hour_sin",
    "hour_cos",
    "is_night_tx",
    "is_high_risk_channel",
    "is_online_channel",
    "is_high_risk_category",
    "is_high_risk_country",
    "is_elevated_country",
    "is_geo_mismatch",
    "customer_risk_tier_num",
    "customer_tx_velocity_24h",
    "is_cross_currency",
]

FEATURE_HUMAN_LABELS = {
    "log_amount_usd": "Log-scaled transaction amount (USD)",
    "amount_to_customer_avg_ratio": "Amount relative to customer baseline",
    "hour_sin": "Cyclical hour-of-day (sin)",
    "hour_cos": "Cyclical hour-of-day (cos)",
    "is_night_tx": "Late-night transaction window (00:00-05:00 UTC)",
    "is_high_risk_channel": "Irreversible high-risk channel (crypto/wire)",
    "is_online_channel": "Card-not-present online channel",
    "is_high_risk_category": "High-volatility merchant category",
    "is_high_risk_country": "High-risk jurisdiction flag",
    "is_elevated_country": "Cross-border hub jurisdiction flag",
    "is_geo_mismatch": "Transaction country differs from customer country",
    "customer_risk_tier_num": "Customer risk tier score",
    "customer_tx_velocity_24h": "24-hour customer transaction velocity",
    "is_cross_currency": "Non-USD currency settlement",
}


def extract_features_dict(record: dict[str, Any]) -> dict[str, float]:
    """Engineer deterministic numeric features from a single transaction dictionary."""
    amount_usd = max(0.01, float(record.get("amount_usd", 1.0)))
    cust_avg = max(1.0, float(record.get("customer_avg_amount_usd", 850.0)))
    hour = int(record.get("hour_of_day", 12)) % 24
    channel = str(record.get("channel", "card")).lower()
    category = str(record.get("merchant_category", "saas")).lower()
    tx_country = str(record.get("country", "US")).upper()
    cust_country = str(record.get("customer_country", tx_country)).upper()
    cust_tier = str(record.get("customer_risk_tier", "low")).lower()
    velocity = float(record.get("customer_tx_velocity_24h", 1))
    currency = str(record.get("original_currency", "USD")).upper()

    angle = (2.0 * math.pi * hour) / 24.0
    return {
        "log_amount_usd": round(math.log1p(amount_usd), 6),
        "amount_to_customer_avg_ratio": round(min(50.0, amount_usd / cust_avg), 6),
        "hour_sin": round(math.sin(angle), 6),
        "hour_cos": round(math.cos(angle), 6),
        "is_night_tx": 1.0 if hour <= 5 else 0.0,
        "is_high_risk_channel": 1.0 if channel in HIGH_RISK_CHANNELS else 0.0,
        "is_online_channel": 1.0 if channel in ELEVATED_CHANNELS else 0.0,
        "is_high_risk_category": 1.0 if category in HIGH_RISK_CATEGORIES else 0.0,
        "is_high_risk_country": 1.0 if tx_country in HIGH_RISK_COUNTRIES else 0.0,
        "is_elevated_country": 1.0 if tx_country in ELEVATED_COUNTRIES else 0.0,
        "is_geo_mismatch": 1.0 if tx_country != cust_country else 0.0,
        "customer_risk_tier_num": float(HIGH_RISK_TIERS.get(cust_tier, 0)),
        "customer_tx_velocity_24h": min(30.0, max(0.0, velocity)),
        "is_cross_currency": 1.0 if currency != "USD" else 0.0,
    }


def build_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    """Vectorized feature matrix builder matching FEATURE_COLUMNS order."""
    rows = [extract_features_dict(row) for row in df.to_dict(orient="records")]
    feat_df = pd.DataFrame(rows, columns=FEATURE_COLUMNS)
    return feat_df.to_numpy(dtype=float)


def build_prediction_explanation(
    features: dict[str, float],
    feature_importances: dict[str, float],
    fraud_probability: float,
) -> list[dict[str, Any]]:
    """Produce human-readable top contributing drivers for a prediction."""
    drivers: list[dict[str, Any]] = []
    for key in FEATURE_COLUMNS:
        val = features.get(key, 0.0)
        imp = float(feature_importances.get(key, 0.0))
        if key in {"hour_sin", "hour_cos"}:
            continue
        signal_strength = val * imp
        if key == "log_amount_usd":
            signal_strength = (val / 10.0) * imp
        elif key == "amount_to_customer_avg_ratio":
            signal_strength = min(2.0, val / 3.0) * imp

        if val > 0 and imp > 0:
            drivers.append(
                {
                    "feature": key,
                    "label": FEATURE_HUMAN_LABELS.get(key, key),
                    "value": round(val, 3),
                    "importance": round(imp, 4),
                    "impact_score": round(signal_strength, 4),
                }
            )

    drivers.sort(key=lambda d: d["impact_score"], reverse=True)
    if not drivers:
        drivers.append(
            {
                "feature": "baseline",
                "label": "Baseline low-risk profile",
                "value": round(fraud_probability, 4),
                "importance": 0.0,
                "impact_score": 0.0,
            }
        )
    return drivers[:5]
