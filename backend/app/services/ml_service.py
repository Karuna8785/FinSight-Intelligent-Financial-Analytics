"""ML fraud detection service integrating scikit-learn/XGBoost artifacts into FastAPI."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from typing import Any

from fastapi import HTTPException, status
import joblib
import numpy as np
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.database.base import utcnow
from app.ml.features import (
    FEATURE_COLUMNS,
    build_prediction_explanation,
    extract_features_dict,
)
from app.models.fraud import FraudPrediction, ModelVersion
from app.models.governance import Alert
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.fraud import AdhocFraudPredictRequest
from app.services.audit_service import record_audit_event
from app.services.risk_service import classify_risk_level, score_and_persist_transaction

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.training.train_models import (  # noqa: E402
    SYNTHETIC_DATA_DISCLAIMER,
    train_and_save_models,
)

MODEL_ARTIFACT_PATH = ROOT_DIR / "ml" / "models" / "fraud_model.joblib"
MODEL_METADATA_PATH = ROOT_DIR / "ml" / "models" / "model_metadata.json"

_CACHED_ARTIFACT: dict[str, Any] | None = None


def ensure_model_loaded() -> tuple[dict[str, Any], dict[str, Any]]:
    """Load persisted model artifact and metadata, training once if missing."""
    global _CACHED_ARTIFACT
    if not MODEL_ARTIFACT_PATH.exists() or not MODEL_METADATA_PATH.exists():
        train_and_save_models()
        _CACHED_ARTIFACT = None

    if _CACHED_ARTIFACT is None:
        _CACHED_ARTIFACT = joblib.load(MODEL_ARTIFACT_PATH)

    metadata = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    return _CACHED_ARTIFACT, metadata


def sync_model_version_record(db: Session, metadata: dict[str, Any]) -> ModelVersion:
    """Ensure the active ModelVersion row exists in database."""
    version_tag = metadata["version_tag"]
    existing = db.scalar(select(ModelVersion).where(ModelVersion.version_tag == version_tag))
    if existing is not None:
        return existing

    # Mark previous active versions inactive
    for prev in db.scalars(select(ModelVersion).where(ModelVersion.is_active.is_(True))).all():
        prev.is_active = False

    metrics = metadata["metrics"]
    mv = ModelVersion(
        model_name=metadata["model_name"],
        version_tag=version_tag,
        algorithm=metadata["algorithm"],
        is_active=True,
        is_synthetic_data=True,
        training_samples=int(metadata["training_samples"]),
        precision_score=float(metrics["precision"]),
        recall_score=float(metrics["recall"]),
        f1_score=float(metrics["f1_score"]),
        roc_auc=float(metrics["roc_auc"]),
        confusion_matrix_json=metrics["confusion_matrix"],
        feature_importance_json=metadata["feature_importance"],
        artifact_path=metadata["artifact_path"],
    )
    db.add(mv)
    db.commit()
    db.refresh(mv)
    return mv


def get_model_metrics(db: Session) -> dict[str, Any]:
    """Return active model evaluation report and algorithm comparison."""
    _, metadata = ensure_model_loaded()
    sync_model_version_record(db, metadata)
    metrics = metadata["metrics"]
    return {
        "model_name": metadata["model_name"],
        "version_tag": metadata["version_tag"],
        "algorithm": metadata["algorithm"],
        "is_synthetic_data": bool(metadata.get("is_synthetic_data", True)),
        "disclaimer": metadata.get("disclaimer", SYNTHETIC_DATA_DISCLAIMER),
        "training_samples": int(metadata["training_samples"]),
        "test_samples": int(metadata["test_samples"]),
        "fraud_rate_pct": float(metadata["fraud_rate_pct"]),
        "precision": float(metrics["precision"]),
        "recall": float(metrics["recall"]),
        "f1_score": float(metrics["f1_score"]),
        "roc_auc": float(metrics["roc_auc"]),
        "confusion_matrix": metrics["confusion_matrix"],
        "feature_importance": metadata["feature_importance"],
        "comparison": metadata["comparison"],
        "trained_at": metadata["trained_at"],
    }


def trigger_model_training(
    db: Session,
    *,
    samples: int,
    seed: int,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> dict[str, Any]:
    """Re-train RF & XGBoost on synthetic data, reload artifact, and audit event."""
    global _CACHED_ARTIFACT
    metadata = train_and_save_models(samples=samples, seed=seed)
    _CACHED_ARTIFACT = joblib.load(MODEL_ARTIFACT_PATH)
    sync_model_version_record(db, metadata)
    record_audit_event(
        db,
        action="ML_MODEL_TRAINED",
        resource_type="model_version",
        resource_id=metadata["version_tag"],
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={
            "algorithm": metadata["algorithm"],
            "f1_score": metadata["metrics"]["f1_score"],
            "roc_auc": metadata["metrics"]["roc_auc"],
            "samples": samples,
        },
        ip_address=ip_address,
    )
    db.commit()
    return get_model_metrics(db)


def predict_adhoc(payload: AdhocFraudPredictRequest) -> dict[str, Any]:
    """Run real-time ML fraud inference on an ad-hoc transaction dictionary."""
    artifact, metadata = ensure_model_loaded()
    features = extract_features_dict(payload.model_dump())
    vec = np.array([[features[col] for col in FEATURE_COLUMNS]], dtype=float)
    prob = float(artifact["pipeline"].predict_proba(vec)[0, 1])
    prob = round(min(0.9999, max(0.0001, prob)), 4)
    label = "fraud" if prob >= payload.threshold else "legitimate"
    risk_score = round(prob * 100.0, 1)
    drivers = build_prediction_explanation(
        features, artifact.get("feature_importance", {}), prob
    )
    return {
        "transaction_id": None,
        "transaction_ref": None,
        "model_version_tag": artifact["version_tag"],
        "algorithm": artifact["algorithm"],
        "fraud_probability": prob,
        "risk_score": risk_score,
        "risk_level": classify_risk_level(risk_score),
        "predicted_label": label,
        "threshold_used": payload.threshold,
        "top_drivers": drivers,
        "disclaimer": metadata.get("disclaimer", SYNTHETIC_DATA_DISCLAIMER),
        "predicted_at": utcnow(),
    }


def predict_for_transaction(
    db: Session,
    *,
    transaction_id: int,
    threshold: float,
    actor: User,
    ip_address: str = "127.0.0.1",
) -> dict[str, Any]:
    """Score a persisted transaction with the ML model, save FraudPrediction, and update RiskScore."""
    tx = db.scalar(
        select(Transaction).options(joinedload(Transaction.customer)).where(Transaction.id == transaction_id)
    )
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found.")

    cust = tx.customer
    cust_avg = float(
        db.scalar(
            select(func.avg(Transaction.amount_usd)).where(Transaction.customer_id == tx.customer_id)
        )
        or 850.0
    )
    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    velocity_24h = int(
        db.scalar(
            select(func.count(Transaction.id)).where(
                Transaction.customer_id == tx.customer_id,
                Transaction.transaction_time >= since_24h,
            )
        )
        or 1
    )

    record = {
        "amount_usd": tx.amount_usd,
        "customer_avg_amount_usd": cust_avg,
        "hour_of_day": tx.transaction_time.hour if tx.transaction_time else 12,
        "channel": tx.channel,
        "merchant_category": tx.merchant_category,
        "country": tx.country,
        "customer_country": cust.country if cust else tx.country,
        "customer_risk_tier": cust.risk_tier if cust else "low",
        "customer_tx_velocity_24h": velocity_24h,
        "original_currency": tx.original_currency,
    }

    artifact, metadata = ensure_model_loaded()
    mv = sync_model_version_record(db, metadata)

    features = extract_features_dict(record)
    vec = np.array([[features[col] for col in FEATURE_COLUMNS]], dtype=float)
    prob = round(float(artifact["pipeline"].predict_proba(vec)[0, 1]), 4)
    label = "fraud" if prob >= threshold else "legitimate"
    drivers = build_prediction_explanation(
        features, artifact.get("feature_importance", {}), prob
    )

    pred = FraudPrediction(
        transaction_id=tx.id,
        model_version_id=mv.id,
        fraud_probability=prob,
        predicted_label=label,
        threshold_used=threshold,
        explanation_json={"top_drivers": drivers},
    )
    db.add(pred)

    risk = score_and_persist_transaction(
        db,
        transaction=tx,
        customer=cust,
        ml_probability=prob,
        recent_tx_count_24h=velocity_24h,
    )

    if label == "fraud":
        tx.is_suspicious = True
        db.add(
            Alert(
                transaction_id=tx.id,
                severity="critical" if prob >= 0.85 else "high",
                title=f"ML Fraud Alert: {tx.transaction_ref}",
                message=(
                    f"{artifact['algorithm']} flagged {tx.transaction_ref} with "
                    f"{prob:.1%} fraud probability (risk {risk.numeric_score}/100)."
                ),
                status="unread",
            )
        )

    record_audit_event(
        db,
        action="FRAUD_PREDICTION_EXECUTED",
        resource_type="transaction",
        resource_id=tx.transaction_ref,
        actor_user_id=actor.id,
        actor_email=actor.email,
        details={
            "fraud_probability": prob,
            "predicted_label": label,
            "model_version": mv.version_tag,
        },
        ip_address=ip_address,
    )
    db.commit()

    return {
        "transaction_id": tx.id,
        "transaction_ref": tx.transaction_ref,
        "model_version_tag": mv.version_tag,
        "algorithm": mv.algorithm,
        "fraud_probability": prob,
        "risk_score": risk.numeric_score,
        "risk_level": risk.risk_level,
        "predicted_label": label,
        "threshold_used": threshold,
        "top_drivers": drivers,
        "disclaimer": metadata.get("disclaimer", SYNTHETIC_DATA_DISCLAIMER),
        "predicted_at": pred.predicted_at,
    }


def list_recent_predictions(db: Session, limit: int = 25) -> list[dict[str, Any]]:
    """Return recent persisted ML predictions with transaction references."""
    rows = list(
        db.scalars(
            select(FraudPrediction)
            .options(
                joinedload(FraudPrediction.transaction),
                joinedload(FraudPrediction.model_version),
            )
            .order_by(desc(FraudPrediction.predicted_at), desc(FraudPrediction.id))
            .limit(limit)
        ).all()
    )
    return [
        {
            "id": p.id,
            "transaction_id": p.transaction_id,
            "transaction_ref": p.transaction.transaction_ref if p.transaction else "",
            "amount_usd": p.transaction.amount_usd if p.transaction else 0.0,
            "model_version_tag": p.model_version.version_tag if p.model_version else "unknown",
            "algorithm": p.model_version.algorithm if p.model_version else "unknown",
            "fraud_probability": p.fraud_probability,
            "predicted_label": p.predicted_label,
            "threshold_used": p.threshold_used,
            "top_drivers": (p.explanation_json or {}).get("top_drivers", []),
            "predicted_at": p.predicted_at,
        }
        for p in rows
    ]
