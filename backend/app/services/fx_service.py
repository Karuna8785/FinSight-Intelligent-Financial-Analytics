"""Simulated multi-currency FX conversion service.

IMPORTANT: All conversion rates in this module are static simulated reference
rates for analytical normalization and are never represented as live market rates.
"""

from __future__ import annotations

from fastapi import HTTPException, status

SIMULATED_FX_TO_USD: dict[str, float] = {
    "USD": 1.0000,
    "EUR": 1.0800,
    "GBP": 1.2700,
    "CAD": 0.7400,
    "AUD": 0.6600,
    "SGD": 0.7450,
    "INR": 0.0120,
    "JPY": 0.0067,
    "CHF": 1.1300,
    "AED": 0.2723,
}

SIMULATED_FX_DISCLAIMER = (
    "All foreign-exchange conversions use static simulated reference rates "
    "(is_simulated_rate=True) for analytics only and do not reflect live market rates."
)


def convert_to_usd(original_amount: float, currency: str) -> tuple[float, float, bool]:
    """Convert original currency amount to USD using simulated rates.

    Returns (amount_usd, simulated_fx_rate, is_simulated_rate).
    """
    code = currency.strip().upper()
    if code not in SIMULATED_FX_TO_USD:
        supported = ", ".join(sorted(SIMULATED_FX_TO_USD))
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported currency '{currency}'. Supported simulated currencies: {supported}.",
        )
    rate = SIMULATED_FX_TO_USD[code]
    amount_usd = round(float(original_amount) * rate, 2)
    return amount_usd, rate, True


def list_supported_currencies() -> list[dict[str, object]]:
    """Return all supported currencies with explicit simulated-rate flags."""
    return [
        {
            "currency": code,
            "simulated_rate_to_usd": rate,
            "is_simulated_rate": True,
        }
        for code, rate in sorted(SIMULATED_FX_TO_USD.items())
    ]
