"""Synthetic financial transaction generator for ML fraud model training.

Generates realistic synthetic transactions with controllable class balance,
geo-mismatch, velocity bursts, high-risk channels, and multi-currency values.
Synthetic data is strictly for experimentation and education and does not
represent real-world banking transaction distributions.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def generate_synthetic_transactions(n_samples: int = 4000, seed: int = 42) -> pd.DataFrame:
    """Create a synthetic labeled financial transaction dataset."""
    rng = np.random.default_rng(seed)

    customer_countries = rng.choice(
        ["US", "GB", "DE", "CA", "IN", "JP"], size=n_samples, p=[0.42, 0.16, 0.12, 0.12, 0.10, 0.08]
    )
    customer_tiers = rng.choice(["low", "medium", "high"], size=n_samples, p=[0.62, 0.26, 0.12])
    customer_avg = rng.lognormal(mean=6.2, sigma=0.75, size=n_samples).clip(40.0, 4500.0)

    channels = rng.choice(
        ["card", "online", "ach", "pos", "wire", "crypto"],
        size=n_samples,
        p=[0.35, 0.26, 0.14, 0.12, 0.08, 0.05],
    )
    categories = rng.choice(
        [
            "saas",
            "travel",
            "supply_chain",
            "utilities",
            "healthcare",
            "luxury_retail",
            "crypto_exchange",
            "financial_services",
        ],
        size=n_samples,
        p=[0.22, 0.15, 0.16, 0.14, 0.11, 0.09, 0.06, 0.07],
    )
    currencies = rng.choice(
        ["USD", "EUR", "GBP", "CAD", "INR", "JPY"],
        size=n_samples,
        p=[0.50, 0.18, 0.12, 0.08, 0.07, 0.05],
    )
    hours = rng.integers(0, 24, size=n_samples)
    velocity = rng.poisson(lam=1.6, size=n_samples)

    # Geo mismatch & high-risk countries occur with higher probability in suspicious rows
    tx_countries = customer_countries.copy()
    mismatch_mask = rng.random(n_samples) < 0.14
    tx_countries[mismatch_mask] = rng.choice(
        ["NG", "SG", "AE", "RU", "GB", "DE"], size=int(mismatch_mask.sum())
    )

    # Transaction amounts tied to customer baseline with heavy-tail spikes
    multipliers = rng.lognormal(mean=-0.1, sigma=0.75, size=n_samples)
    spike_mask = rng.random(n_samples) < 0.08
    multipliers[spike_mask] *= rng.uniform(4.0, 14.0, size=int(spike_mask.sum()))
    amounts_usd = np.round((customer_avg * multipliers).clip(10.0, 85000.0), 2)

    # Latent fraud log-odds combining realistic behavioral signals + stochastic noise
    logits = (
        -5.0
        + 1.65 * (amounts_usd >= 9000).astype(float)
        + 1.50 * ((amounts_usd / customer_avg) >= 4.0).astype(float)
        + 1.85 * np.isin(channels, ["crypto", "wire"]).astype(float)
        + 0.65 * (channels == "online").astype(float)
        + 1.55 * np.isin(categories, ["crypto_exchange", "luxury_retail"]).astype(float)
        + 2.10 * np.isin(tx_countries, ["NG", "RU", "KP", "IR", "VE"]).astype(float)
        + 0.85 * np.isin(tx_countries, ["AE", "SG"]).astype(float)
        + 1.75 * (tx_countries != customer_countries).astype(float)
        + 1.15 * (customer_tiers == "high").astype(float)
        + 1.45 * (velocity >= 4).astype(float)
        + 1.10 * (hours <= 4).astype(float)
        + rng.normal(0.0, 0.45, size=n_samples)
    )
    probs = 1.0 / (1.0 + np.exp(-logits))
    is_fraud = (rng.random(n_samples) < probs).astype(int)

    return pd.DataFrame(
        {
            "amount_usd": amounts_usd,
            "customer_avg_amount_usd": np.round(customer_avg, 2),
            "hour_of_day": hours,
            "channel": channels,
            "merchant_category": categories,
            "country": tx_countries,
            "customer_country": customer_countries,
            "customer_risk_tier": customer_tiers,
            "customer_tx_velocity_24h": velocity,
            "original_currency": currencies,
            "is_fraud": is_fraud,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic fraud dataset CSV.")
    parser.add_argument("--samples", type=int, default=4000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "data" / "synthetic" / "synthetic_transactions.csv",
    )
    args = parser.parse_args()

    df = generate_synthetic_transactions(n_samples=args.samples, seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    fraud_rate = df["is_fraud"].mean() * 100
    print(f"Generated {len(df)} synthetic rows ({fraud_rate:.2f}% fraud) -> {args.out}")


if __name__ == "__main__":
    main()
