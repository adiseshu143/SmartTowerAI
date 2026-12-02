"""Inference service reusing cached Joblib models or database-stored model blobs."""
import io
from pathlib import Path
from typing import Any, Dict, Optional

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.ml.feature_engineering import engineer_prediction_features
from app.ml.train import TARGETS
from app.models.entities import ModelRun


_MEMORY_MODEL_CACHE: Dict[int, tuple[str, Dict[str, Any]]] = {}


def load_latest_bundle(model_dir: Path, building_id: int, db: Optional[Session] = None) -> Dict[str, Any]:
    """Load model bundle from warm memory cache -> /tmp disk cache -> database artifact_blob."""
    latest_path = model_dir / f"building_{building_id}_latest.joblib"

    if db is not None:
        run = (
            db.query(ModelRun)
            .filter(ModelRun.building_id == building_id)
            .order_by(ModelRun.trained_at.desc(), ModelRun.id.desc())
            .first()
        )
        if run:
            cached = _MEMORY_MODEL_CACHE.get(building_id)
            if cached and cached[0] == run.version:
                return cached[1]
            if run.artifact_blob:
                bundle = joblib.load(io.BytesIO(run.artifact_blob))
                _MEMORY_MODEL_CACHE[building_id] = (run.version, bundle)
                try:
                    model_dir.mkdir(parents=True, exist_ok=True)
                    latest_path.write_bytes(run.artifact_blob)
                except OSError:
                    pass
                return bundle

    if building_id in _MEMORY_MODEL_CACHE:
        return _MEMORY_MODEL_CACHE[building_id][1]

    if latest_path.exists():
        bundle = joblib.load(latest_path)
        _MEMORY_MODEL_CACHE[building_id] = (bundle.get("version", "latest"), bundle)
        return bundle

    raise FileNotFoundError("No trained ML model found for this building. Train models first.")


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
