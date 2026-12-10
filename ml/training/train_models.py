"""Train and benchmark Random Forest and XGBoost fraud classifiers on synthetic data."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.ml.features import FEATURE_COLUMNS, build_feature_matrix  # noqa: E402
from ml.evaluation.evaluate import compute_classification_metrics  # noqa: E402
from ml.training.generate_data import generate_synthetic_transactions  # noqa: E402

SYNTHETIC_DATA_DISCLAIMER = (
    "Metrics are computed on a synthetic transaction test split for development and "
    "demonstration only. They do not represent real-world production banking accuracy."
)


def train_and_save_models(
    *,
    samples: int = 4000,
    seed: int = 42,
    models_dir: Path | None = None,
    data_path: Path | None = None,
) -> dict[str, Any]:
    """Generate/load synthetic data, train RF & XGBoost, evaluate, and save best artifact."""
    target_models_dir = models_dir or (ROOT_DIR / "ml" / "models")
    target_data_path = data_path or (ROOT_DIR / "data" / "synthetic" / "synthetic_transactions.csv")
    target_models_dir.mkdir(parents=True, exist_ok=True)
    target_data_path.parent.mkdir(parents=True, exist_ok=True)

    df = generate_synthetic_transactions(n_samples=samples, seed=seed)
    df.to_csv(target_data_path, index=False)

    X = build_feature_matrix(df)
    y = df["is_fraud"].to_numpy(dtype=int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=seed, stratify=y
    )

    pos_count = max(1, int((y_train == 1).sum()))
    neg_count = max(1, int((y_train == 0).sum()))
    scale_pos_weight = round(neg_count / pos_count, 2)

    rf_pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=160,
                    max_depth=10,
                    class_weight="balanced",
                    random_state=seed,
                    n_jobs=-1,
                ),
            ),
        ]
    )
    rf_pipeline.fit(X_train, y_train)
    rf_probs = rf_pipeline.predict_proba(X_test)[:, 1]
    rf_metrics = compute_classification_metrics(y_test, rf_probs, threshold=0.5)

    xgb_pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "clf",
                XGBClassifier(
                    n_estimators=160,
                    max_depth=5,
                    learning_rate=0.08,
                    subsample=0.9,
                    colsample_bytree=0.9,
                    scale_pos_weight=scale_pos_weight,
                    eval_metric="logloss",
                    random_state=seed,
                    n_jobs=1,
                ),
            ),
        ]
    )
    xgb_pipeline.fit(X_train, y_train)
    xgb_probs = xgb_pipeline.predict_proba(X_test)[:, 1]
    xgb_metrics = compute_classification_metrics(y_test, xgb_probs, threshold=0.5)

    candidates = [
        ("XGBoostClassifier", xgb_pipeline, xgb_metrics),
        ("RandomForestClassifier", rf_pipeline, rf_metrics),
    ]
    best_algo, best_pipeline, best_metrics = max(
        candidates, key=lambda item: (item[2]["f1_score"], item[2]["roc_auc"])
    )

    clf_step = best_pipeline.named_steps["clf"]
    raw_importances = getattr(clf_step, "feature_importances_", [0.0] * len(FEATURE_COLUMNS))
    feature_importance = {
        col: round(float(imp), 4) for col, imp in zip(FEATURE_COLUMNS, raw_importances)
    }

    version_tag = datetime.now(timezone.utc).strftime("v%Y%m%d.%H%M%S")
    artifact_path = target_models_dir / "fraud_model.joblib"
    metadata_path = target_models_dir / "model_metadata.json"

    joblib.dump(
        {
            "pipeline": best_pipeline,
            "feature_columns": FEATURE_COLUMNS,
            "feature_importance": feature_importance,
            "algorithm": best_algo,
            "version_tag": version_tag,
        },
        artifact_path,
    )

    metadata = {
        "model_name": "FinSight Fraud Classifier",
        "version_tag": version_tag,
        "algorithm": best_algo,
        "is_synthetic_data": True,
        "disclaimer": SYNTHETIC_DATA_DISCLAIMER,
        "training_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "fraud_rate_pct": round(float(y.mean() * 100.0), 2),
        "metrics": best_metrics,
        "feature_importance": feature_importance,
        "comparison": [
            {"algorithm": "XGBoostClassifier", **xgb_metrics},
            {"algorithm": "RandomForestClassifier", **rf_metrics},
        ],
        "artifact_path": str(artifact_path.relative_to(ROOT_DIR).as_posix()),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    summary = train_and_save_models()
    print(json.dumps(summary, indent=2))
