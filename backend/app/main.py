"""FastAPI application entrypoint for FinSight Intelligent Financial Analytics."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.analytics import router as analytics_router
from app.api.v1.api_keys import router as api_keys_router
from app.api.v1.audit import router as audit_router
from app.api.v1.auth import router as auth_router
from app.api.v1.compliance import router as compliance_router
from app.api.v1.customers import router as customers_router
from app.api.v1.data_quality import router as data_quality_router
from app.api.v1.fraud import router as fraud_router
from app.api.v1.governance import router as governance_router
from app.api.v1.health import router as health_router
from app.api.v1.reconciliation import router as reconciliation_router
from app.api.v1.risk import router as risk_router
from app.api.v1.rules import router as rules_router
from app.api.v1.transactions import router as transactions_router
from app.api.v1.webhooks import router as webhooks_router
from app.core.config import get_settings
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import SessionLocal, engine
from app.middleware import (
    CorrelationLoggingMiddleware,
    RateLimitMiddleware,
    SecurityHeadersMiddleware,
)
import app.models  # noqa: F401


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize schema and seed baseline data on startup."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    yield


def create_app() -> FastAPI:
    """Application factory creating the configured FastAPI instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "FinSight AI-Powered Financial Intelligence, Transaction Processing, "
            "Reconciliation, Forecasting, and Fraud Analytics Platform."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(
        RateLimitMiddleware,
        max_requests=settings.rate_limit_requests_per_minute,
        window_seconds=settings.rate_limit_window_seconds,
    )
    app.add_middleware(
        SecurityHeadersMiddleware,
        enable_hsts=settings.app_env == "production",
    )
    app.add_middleware(CorrelationLoggingMiddleware)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": "finsight-api"}

    app.include_router(health_router)

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(api_keys_router, prefix=settings.api_v1_prefix)
    app.include_router(audit_router, prefix=settings.api_v1_prefix)
    app.include_router(customers_router, prefix=settings.api_v1_prefix)
    app.include_router(transactions_router, prefix=settings.api_v1_prefix)
    app.include_router(risk_router, prefix=settings.api_v1_prefix)
    app.include_router(fraud_router, prefix=settings.api_v1_prefix)
    app.include_router(analytics_router, prefix=settings.api_v1_prefix)
    app.include_router(reconciliation_router, prefix=settings.api_v1_prefix)
    app.include_router(governance_router, prefix=settings.api_v1_prefix)
    app.include_router(webhooks_router, prefix=settings.api_v1_prefix)
    app.include_router(rules_router, prefix=settings.api_v1_prefix)
    app.include_router(data_quality_router, prefix=settings.api_v1_prefix)
    app.include_router(compliance_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
