"""Inference service reusing saved Joblib models."""
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd

from app.ml.feature_engineering import engineer_prediction_features
from app.ml.train import TARGETS


def load_latest_bundle(model_dir: Path, building_id: int) -> Dict[str, Any]:
    latest_path = model_dir / f"building_{building_id}_latest.joblib"
    if not latest_path.exists():
        raise FileNotFoundError("No trained ML model found for this building. Train models first.")
    return joblib.load(latest_path)


def predict_single_point(
    bundle: Dict[str, Any],
    timestamp: str,
    occupancy: int,
    outdoor_temperature_c: float,
    indoor_temperature_c: float,
    humidity_percent: float,
    equipment_operating_hours: float,
) -> Dict[str, float]:
    """Predict expected electricity, water, and equipment consumption for one operating point."""
    cfg = bundle["config"]
    row_df = pd.DataFrame(
        [
            {
                "timestamp": timestamp,
                "occupancy": occupancy,
                "outdoor_temperature_c": outdoor_temperature_c,
                "indoor_temperature_c": indoor_temperature_c,
                "humidity_percent": humidity_percent,
                "equipment_operating_hours": equipment_operating_hours,
            }
        ]
    )
    X = engineer_prediction_features(
        row_df,
        max_occupancy=cfg["max_occupancy"],
        operating_start_hour=cfg["operating_start_hour"],
        operating_end_hour=cfg["operating_end_hour"],
    )
    out: Dict[str, float] = {}
    for target_col, pred_col in TARGETS.items():
        val = float(np.clip(bundle["rf_models"][target_col].predict(X)[0], 0.0, None))
        out[pred_col] = round(val, 2)
    return out
