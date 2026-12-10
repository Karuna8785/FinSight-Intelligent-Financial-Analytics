"""AI/ML Fraud Detection API router."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.deps import get_client_ip, get_current_user, require_roles
from app.database.session import get_db
from app.models.user import User
from app.schemas.fraud import (
    AdhocFraudPredictRequest,
    FraudPredictionOut,
    ModelMetricsOut,
    TrainModelRequest,
)
from app.services.ml_intelligence_service import (
    get_customer_segmentation,
    get_feature_drift_report,
    get_isolation_forest_anomalies,
    run_cost_threshold_optimization,
)
from app.services.ml_service import (
    get_model_metrics,
    list_recent_predictions,
    predict_adhoc,
    predict_for_transaction,
    trigger_model_training,
)

router = APIRouter(prefix="/fraud", tags=["AI/ML Fraud Detection"])


@router.get("/model-metrics", response_model=ModelMetricsOut)
def model_metrics(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelMetricsOut:
    """Return active ML model evaluation metrics, confusion matrix, and model comparison."""
    return ModelMetricsOut(**get_model_metrics(db))


@router.post("/train", response_model=ModelMetricsOut)
def train_model(
    payload: TrainModelRequest,
    request: Request,
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> ModelMetricsOut:
    """Train Random Forest & XGBoost on synthetic data and promote the top-scoring model."""
    result = trigger_model_training(
        db,
        samples=payload.samples,
        seed=payload.seed,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return ModelMetricsOut(**result)


@router.post("/predict-adhoc", response_model=FraudPredictionOut)
def predict_adhoc_tx(
    payload: AdhocFraudPredictRequest,
    _user: User = Depends(get_current_user),
) -> FraudPredictionOut:
    """Run real-time ML fraud prediction on an interactive simulation payload."""
    return FraudPredictionOut(**predict_adhoc(payload))


@router.post("/predict/{transaction_id}", response_model=FraudPredictionOut)
def score_transaction(
    transaction_id: int,
    request: Request,
    threshold: float = Query(default=0.5, ge=0.05, le=0.95),
    actor: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> FraudPredictionOut:
    """Score a persisted transaction with the ML classifier and store explanation."""
    result = predict_for_transaction(
        db,
        transaction_id=transaction_id,
        threshold=threshold,
        actor=actor,
        ip_address=get_client_ip(request),
    )
    return FraudPredictionOut(**result)


@router.get("/predictions")
def recent_predictions(
    limit: int = Query(default=25, ge=1, le=100),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List recent ML fraud predictions."""
    return list_recent_predictions(db, limit=limit)


@router.get("/drift-monitor")
def drift_monitor(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Compute Population Stability Index (PSI) drift metrics across key features."""
    return get_feature_drift_report(db)


@router.get("/anomalies")
def isolation_forest_anomalies(
    contamination: float = Query(default=0.12, ge=0.02, le=0.45),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Run unsupervised Isolation Forest anomaly detection across transactions."""
    return get_isolation_forest_anomalies(db, contamination=contamination)


@router.get("/customer-segments")
def customer_segments(
    n_clusters: int = Query(default=4, ge=2, le=8),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Segment customers into spending personas using K-Means clustering."""
    return get_customer_segmentation(db, n_clusters=n_clusters)


@router.post("/threshold-optimizer")
def threshold_optimizer(
    false_positive_cost: float = Query(default=15.0, gt=0.0),
    false_negative_cost: float = Query(default=450.0, gt=0.0),
    _user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> dict:
    """Optimize classification threshold for minimum expected fraud + review cost."""
    return run_cost_threshold_optimization(
        db,
        false_positive_cost=false_positive_cost,
        false_negative_cost=false_negative_cost,
    )
