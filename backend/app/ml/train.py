"""Training pipeline for SmartTower AI ML models.

Trains:
- Random Forest Regressors (primary) for Total Electricity, Water, and 6 Equipment subsystems
- Linear Regression & Historical Mean baselines for benchmarking
- Isolation Forest + residual anomaly detector (evaluated against ground truth when available)
- K-Means operational usage pattern clustering

Uses chronological 70% / 15% / 15% splits and excludes known anomalous intervals from
training baseline fitting so persistent faults are not learned as normal expectations.
"""
from datetime import datetime, timezone
import io
import os
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from app.ml.anomaly_detection import detect_anomalies, fit_isolation_forest
from app.ml.clustering import fit_operational_clusters
from app.ml.evaluation import compute_anomaly_classification_metrics, compute_regression_metrics
from app.ml.feature_engineering import PREDICTION_FEATURES, engineer_prediction_features


TARGETS = {
    "electricity_kwh": "expected_electricity_kwh",
    "water_litres": "expected_water_litres",
    "hvac_kwh": "expected_hvac_kwh",
    "lighting_kwh": "expected_lighting_kwh",
    "elevator_kwh": "expected_elevator_kwh",
    "pump_kwh": "expected_pump_kwh",
    "ventilation_kwh": "expected_ventilation_kwh",
    "other_equipment_kwh": "expected_other_kwh",
}


def train_building_models(
    df: pd.DataFrame,
    building_id: int,
    model_dir: Path,
    max_occupancy: int = 1500,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    deviation_threshold_pct: float = 20.0,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Train all ML models chronologically, evaluate on val/test, persist via Joblib."""
    work = df.sort_values("timestamp").reset_index(drop=True)
    n = len(work)
    if n < 48:
        raise ValueError(f"At least 48 hourly records are needed for chronological ML splits (got {n}).")

    X_all = engineer_prediction_features(
        work,
        max_occupancy=max_occupancy,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
    )

    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    train_df = work.iloc[:train_end].copy()
    val_df = work.iloc[train_end:val_end].copy()
    test_df = work.iloc[val_end:].copy()

    X_train_full = X_all.iloc[:train_end]
    X_val = X_all.iloc[train_end:val_end]
    X_test = X_all.iloc[val_end:]

    # Train primarily on normal periods so anomalies do not corrupt expected baselines
    if "is_anomaly_gt" in train_df.columns and (~train_df["is_anomaly_gt"]).sum() >= 24:
        normal_mask = ~train_df["is_anomaly_gt"].astype(bool)
    else:
        normal_mask = pd.Series(True, index=train_df.index)

    X_train_norm = X_train_full.loc[normal_mask]
    train_norm_df = train_df.loc[normal_mask]

    rf_models: Dict[str, RandomForestRegressor] = {}
    lr_models: Dict[str, LinearRegression] = {}
    regression_metrics: Dict[str, Any] = {}

    for target_col in TARGETS:
        y_train = train_norm_df[target_col].to_numpy(dtype=float)
        y_val = val_df[target_col].to_numpy(dtype=float)
        y_test = test_df[target_col].to_numpy(dtype=float)

        # Evaluate regression accuracy on normal test rows if ground-truth labels exist, plus full test
        if "is_anomaly_gt" in test_df.columns and (~test_df["is_anomaly_gt"]).sum() >= 5:
            test_norm_mask = (~test_df["is_anomaly_gt"].astype(bool)).to_numpy()
        else:
            test_norm_mask = np.ones(len(test_df), dtype=bool)

        is_vercel = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
        rf = RandomForestRegressor(
            n_estimators=30 if is_vercel else 60,
            max_depth=8 if is_vercel else 10,
            min_samples_leaf=4,
            random_state=random_state,
            n_jobs=1,
        )
        rf.fit(X_train_norm, y_train)
        rf_models[target_col] = rf

        lr = LinearRegression()
        lr.fit(X_train_norm, y_train)
        lr_models[target_col] = lr

        mean_baseline = float(np.mean(y_train))

        rf_val_pred = np.clip(rf.predict(X_val), 0.0, None)
        rf_test_pred = np.clip(rf.predict(X_test), 0.0, None)
        lr_test_pred = np.clip(lr.predict(X_test), 0.0, None)
        mean_test_pred = np.full_like(y_test, fill_value=mean_baseline)

        regression_metrics[target_col] = {
            "random_forest_val": compute_regression_metrics(y_val, rf_val_pred),
            "random_forest_test_all": compute_regression_metrics(y_test, rf_test_pred),
            "random_forest_test_normal": compute_regression_metrics(y_test[test_norm_mask], rf_test_pred[test_norm_mask]),
            "linear_regression_test_normal": compute_regression_metrics(y_test[test_norm_mask], lr_test_pred[test_norm_mask]),
            "historical_mean_test_normal": compute_regression_metrics(y_test[test_norm_mask], mean_test_pred[test_norm_mask]),
        }

    # Feature importance from primary electricity and water Random Forest models
    elec_importances = {
        feat: round(float(imp), 4)
        for feat, imp in sorted(
            zip(PREDICTION_FEATURES, rf_models["electricity_kwh"].feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }
    water_importances = {
        feat: round(float(imp), 4)
        for feat, imp in sorted(
            zip(PREDICTION_FEATURES, rf_models["water_litres"].feature_importances_),
            key=lambda x: x[1],
            reverse=True,
        )
    }

    # Generate predictions across full dataset for Isolation Forest, Efficiency, and Analytics
    pred_df = pd.DataFrame({"timestamp": work["timestamp"]})
    for target_col, pred_col in TARGETS.items():
        pred_df[pred_col] = np.clip(rf_models[target_col].predict(X_all), 0.0, None).round(2)

    # Fit Isolation Forest on normal training slice residuals
    train_pred_norm = pred_df.iloc[:train_end].loc[normal_mask]
    iso_scaler, iso_model = fit_isolation_forest(
        train_norm_df,
        train_pred_norm,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
        max_occupancy=max_occupancy,
        random_state=random_state,
    )

    detected_anomalies, flagged_mask = detect_anomalies(
        work,
        pred_df,
        iso_scaler,
        iso_model,
        deviation_threshold_pct=deviation_threshold_pct,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
        max_occupancy=max_occupancy,
    )

    anomaly_eval = {}
    if "is_anomaly_gt" in work.columns and work["is_anomaly_gt"].sum() > 0:
        gt = work["is_anomaly_gt"].to_numpy(dtype=bool)
        anomaly_eval = {
            "overall": compute_anomaly_classification_metrics(gt, flagged_mask),
            "test_split": compute_anomaly_classification_metrics(gt[val_end:], flagged_mask[val_end:]),
            "ground_truth_count": int(gt.sum()),
            "detected_count": int(flagged_mask.sum()),
        }
    else:
        anomaly_eval = {
            "overall": None,
            "note": "No ground-truth anomaly labels present in uploaded dataset.",
            "detected_count": int(flagged_mask.sum()),
        }

    # Fit K-Means Operational Pattern Clustering
    cluster_scaler, cluster_model, cluster_names, cluster_summary, cluster_ids = fit_operational_clusters(
        work,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
        max_occupancy=max_occupancy,
        random_state=random_state,
    )
    pred_df["cluster_id"] = cluster_ids
    pred_df["cluster_label"] = [cluster_names.get(int(c), "Normal Office Hours") for c in cluster_ids]

    version = datetime.now(timezone.utc).strftime("v%Y%m%d_%H%M%S")
    artifact_file = model_dir / f"building_{building_id}_{version}.joblib"
    latest_file = model_dir / f"building_{building_id}_latest.joblib"

    bundle = {
        "version": version,
        "building_id": building_id,
        "features": PREDICTION_FEATURES,
        "rf_models": rf_models,
        "lr_models": lr_models,
        "iso_scaler": iso_scaler,
        "iso_model": iso_model,
        "cluster_scaler": cluster_scaler,
        "cluster_model": cluster_model,
        "cluster_names": cluster_names,
        "config": {
            "max_occupancy": max_occupancy,
            "operating_start_hour": operating_start_hour,
            "operating_end_hour": operating_end_hour,
            "deviation_threshold_pct": deviation_threshold_pct,
        },
    }
    buf = io.BytesIO()
    joblib.dump(bundle, buf, compress=3)
    artifact_bytes = buf.getvalue()

    try:
        model_dir.mkdir(parents=True, exist_ok=True)
        artifact_file.write_bytes(artifact_bytes)
        latest_file.write_bytes(artifact_bytes)
    except OSError:
        pass

    metrics_payload = {
        "electricity": regression_metrics["electricity_kwh"],
        "water": regression_metrics["water_litres"],
        "equipment": {
            k: regression_metrics[k]["random_forest_test_normal"]
            for k in ("hvac_kwh", "lighting_kwh", "elevator_kwh", "pump_kwh", "ventilation_kwh", "other_equipment_kwh")
        },
        "anomaly_detection": anomaly_eval,
        "limitations": [
            "Models are trained on historical/synthetic operating patterns; accuracy depends on sensor coverage and occupancy logging.",
            "Random Forest predictions reflect expected baseline demand under given weather and occupancy, not certified ASHRAE energy audits.",
            "Anomaly flags indicate statistical deviation requiring facility inspection, not confirmed physical hardware failure.",
        ],
    }

    return {
        "version": version,
        "artifact_path": str(artifact_file),
        "artifact_blob": artifact_bytes,
        "train_size": len(train_df),
        "val_size": len(val_df),
        "test_size": len(test_df),
        "feature_config": {"features": PREDICTION_FEATURES, "normal_rows_used_for_train": int(normal_mask.sum())},
        "metrics": metrics_payload,
        "feature_importance": {"electricity": elec_importances, "water": water_importances},
        "cluster_summary": cluster_summary,
        "predictions_df": pred_df,
        "anomalies": detected_anomalies,
    }
