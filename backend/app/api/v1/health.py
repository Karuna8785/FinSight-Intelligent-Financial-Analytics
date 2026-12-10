"""Kubernetes-style health/readiness probes and Prometheus observability metrics."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Response, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.governance import Alert
from app.models.investigation import Investigation
from app.models.transaction import Transaction

router = APIRouter(tags=["Observability & Health"])


@router.get("/health/live")
def liveness_probe() -> dict[str, str]:
    """Liveness check confirming the ASGI event loop is responsive."""
    return {"status": "live", "service": "finsight-api"}


@router.get("/health/ready")
def readiness_probe(db: Session = Depends(get_db)) -> Response:
    """Readiness check validating database connectivity and ML model availability."""
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False

    model_path = Path(__file__).resolve().parents[4] / "ml" / "models" / "fraud_model.joblib"
    ml_ready = model_path.exists()

    payload = {
        "status": "ready" if db_ok else "degraded",
        "checks": {
            "database": "ok" if db_ok else "error",
            "ml_model_artifact": "ok" if ml_ready else "missing",
        },
    }
    code = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)


@router.get("/metrics", response_class=PlainTextResponse)
def prometheus_metrics(db: Session = Depends(get_db)) -> str:
    """Expose FinSight platform operational counters in Prometheus text format."""
    total_tx = int(db.scalar(select(func.count(Transaction.id))) or 0)
    suspicious_tx = int(
        db.scalar(select(func.count(Transaction.id)).where(Transaction.is_suspicious.is_(True)))
        or 0
    )
    total_volume = float(db.scalar(select(func.coalesce(func.sum(Transaction.amount_usd), 0.0))) or 0.0)
    open_alerts = int(
        db.scalar(select(func.count(Alert.id)).where(Alert.status.in_(["open", "unread"]))) or 0
    )
    open_cases = int(
        db.scalar(
            select(func.count(Investigation.id)).where(
                Investigation.status.in_(["open", "in_review", "escalated"])
            )
        )
        or 0
    )

    lines = [
        "# HELP finsight_transactions_total Total persisted financial transactions.",
        "# TYPE finsight_transactions_total counter",
        f"finsight_transactions_total {total_tx}",
        "# HELP finsight_transactions_suspicious_total Flagged suspicious transactions.",
        "# TYPE finsight_transactions_suspicious_total gauge",
        f"finsight_transactions_suspicious_total {suspicious_tx}",
        "# HELP finsight_transaction_volume_usd_total Cumulative USD equivalent transaction volume.",
        "# TYPE finsight_transaction_volume_usd_total counter",
        f"finsight_transaction_volume_usd_total {total_volume:.2f}",
        "# HELP finsight_alerts_open Active unacknowledged alerts.",
        "# TYPE finsight_alerts_open gauge",
        f"finsight_alerts_open {open_alerts}",
        "# HELP finsight_investigations_open Open fraud investigation cases.",
        "# TYPE finsight_investigations_open gauge",
        f"finsight_investigations_open {open_cases}",
    ]
    return "\n".join(lines) + "\n"
