"""Seasonal decomposition cashflow forecaster with 95% confidence bounds."""

from __future__ import annotations

import numpy as np


def forecast_seasonal_cashflow(
    series: list[float],
    horizon: int = 7,
    season_length: int = 7,
) -> dict[str, object]:
    """Forecast *horizon* future points using linear trend + additive seasonal indices."""
    if len(series) < max(season_length, 4):
        raise ValueError(f"series must have at least {max(season_length, 4)} observations")
    if horizon < 1:
        raise ValueError(f"horizon must be >= 1, got {horizon}")

    y = np.asarray(series, dtype=float)
    x = np.arange(len(y), dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    trend = slope * x + intercept
    residuals = y - trend

    seasonal = np.zeros(season_length, dtype=float)
    for idx in range(season_length):
        seasonal[idx] = float(np.mean(residuals[idx::season_length]))
    seasonal -= float(np.mean(seasonal))

    fitted = trend + np.array([seasonal[i % season_length] for i in range(len(y))])
    rmse = float(np.sqrt(np.mean((y - fitted) ** 2)))

    forecast: list[dict[str, float]] = []
    for step in range(horizon):
        t = len(y) + step
        point = float(slope * t + intercept + seasonal[t % season_length])
        margin = 1.96 * rmse * (1.0 + 0.05 * step)
        forecast.append(
            {
                "step": step + 1,
                "predicted": round(point, 2),
                "lower_95": round(point - margin, 2),
                "upper_95": round(point + margin, 2),
            }
        )

    return {
        "slope": round(float(slope), 4),
        "rmse": round(rmse, 4),
        "season_length": season_length,
        "forecast": forecast,
    }
