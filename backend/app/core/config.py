"""Application configuration settings loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel


def _default_sqlite_url() -> str:
    backend_dir = Path(__file__).resolve().parents[2]
    return f"sqlite:///{(backend_dir / 'finsight.db').as_posix()}"


class Settings(BaseModel):
    """Typed runtime settings for FinSight FastAPI backend."""

    app_name: str = os.getenv("APP_NAME", "FinSight - Intelligent Financial Analytics")
    app_env: str = os.getenv("APP_ENV", "development")
    debug: bool = os.getenv("DEBUG", "true").lower() in {"1", "true", "yes"}
    api_v1_prefix: str = "/api/v1"

    database_url: str = os.getenv("DATABASE_URL") or _default_sqlite_url()

    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY", "finsight-dev-secret-change-in-production-9f8e7d6c"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
    refresh_token_expire_days: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "14"))
    rate_limit_requests_per_minute: int = int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "300"))
    rate_limit_window_seconds: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

    default_high_risk_threshold: float = float(
        os.getenv("DEFAULT_FRAUD_HIGH_RISK_THRESHOLD", "0.75")
    )
    default_medium_risk_threshold: float = float(
        os.getenv("DEFAULT_FRAUD_MEDIUM_RISK_THRESHOLD", "0.40")
    )

    cors_origins: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
