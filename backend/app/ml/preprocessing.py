"""Data preprocessing, validation, reconciliation, and quality scoring."""
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd


SUBSYSTEM_COLS = [
    "hvac_kwh",
    "lighting_kwh",
    "elevator_kwh",
    "pump_kwh",
    "ventilation_kwh",
    "other_equipment_kwh",
]

REQUIRED_INPUT_COLS = [
    "timestamp",
    "occupancy",
    "outdoor_temperature_c",
    "indoor_temperature_c",
    "humidity_percent",
    "electricity_kwh",
    "water_litres",
    "hvac_kwh",
    "lighting_kwh",
    "elevator_kwh",
    "pump_kwh",
    "ventilation_kwh",
    "other_equipment_kwh",
    "equipment_operating_hours",
]

NON_NEGATIVE_COLS = [
    "occupancy",
    "humidity_percent",
    "electricity_kwh",
    "water_litres",
    "equipment_operating_hours",
    *SUBSYSTEM_COLS,
]


@dataclass
class ValidationResult:
    df: pd.DataFrame
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    quality_score: float
    quality_report: Dict[str, Any]


def validate_and_preprocess_dataframe(raw_df: pd.DataFrame, building_id: int) -> ValidationResult:
    """Validate uploaded/generated CSV records, clean recoverable issues, and return quality metrics."""
    errors: List[str] = []
    warnings: List[str] = []

    if raw_df is None or raw_df.empty:
        return ValidationResult(
            df=pd.DataFrame(),
            is_valid=False,
            errors=["Dataset is empty. Provide at least 24 hourly records."],
            warnings=[],
            quality_score=0.0,
            quality_report={"row_count": 0},
        )

    df = raw_df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing_cols = [c for c in REQUIRED_INPUT_COLS if c not in df.columns]
    if missing_cols:
        return ValidationResult(
            df=pd.DataFrame(),
            is_valid=False,
            errors=[f"Missing required columns: {', '.join(missing_cols)}"],
            warnings=[],
            quality_score=0.0,
            quality_report={"missing_columns": missing_cols},
        )

    initial_rows = len(df)
    df["building_id"] = building_id

    # Parse timestamps
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    invalid_ts_count = int(df["timestamp"].isna().sum())
    if invalid_ts_count == initial_rows:
        return ValidationResult(
            df=pd.DataFrame(),
            is_valid=False,
            errors=["All timestamp values are invalid or unparseable."],
            warnings=[],
            quality_score=0.0,
            quality_report={"invalid_timestamps": invalid_ts_count},
        )
    if invalid_ts_count > 0:
        warnings.append(f"Dropped {invalid_ts_count} row(s) with invalid timestamps.")
        df = df.dropna(subset=["timestamp"])

    # Numeric conversion
    numeric_cols = [
        "occupancy",
        "outdoor_temperature_c",
        "indoor_temperature_c",
        "humidity_percent",
        "electricity_kwh",
        "water_litres",
        "equipment_operating_hours",
        *SUBSYSTEM_COLS,
    ]
    missing_values_total = 0
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        col_na = int(df[col].isna().sum())
        if col_na > 0:
            missing_values_total += col_na

    if missing_values_total > 0:
        warnings.append(f"Imputed {missing_values_total} missing numeric cell(s) via time-ordered interpolation/median.")

    # Sort chronologically before interpolation
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Detect and drop duplicate timestamps (keep latest)
    duplicate_count = int(df.duplicated(subset=["timestamp"]).sum())
    if duplicate_count > 0:
        warnings.append(f"Removed {duplicate_count} duplicate timestamp record(s).")
        df = df.drop_duplicates(subset=["timestamp"], keep="last").reset_index(drop=True)

    # Check negative values BEFORE imputation
    negative_counts: Dict[str, int] = {}
    for col in NON_NEGATIVE_COLS:
        neg_n = int((df[col] < 0).sum())
        if neg_n > 0:
            negative_counts[col] = neg_n
    if negative_counts:
        bad_summary = ", ".join(f"{k}: {v}" for k, v in negative_counts.items())
        return ValidationResult(
            df=pd.DataFrame(),
            is_valid=False,
            errors=[f"Negative values are invalid for consumption/occupancy fields ({bad_summary})."],
            warnings=warnings,
            quality_score=0.0,
            quality_report={"negative_counts": negative_counts},
        )

    # Interpolate / fill any numeric NaNs cleanly
    for col in numeric_cols:
        if df[col].isna().any():
            df[col] = df[col].interpolate(method="linear", limit_direction="both")
            if df[col].isna().any():
                df[col] = df[col].fillna(df[col].median() if not np.isnan(df[col].median()) else 0.0)

    df["occupancy"] = df["occupancy"].round().astype(int)
    df["humidity_percent"] = df["humidity_percent"].clip(0.0, 100.0)
    df["equipment_operating_hours"] = df["equipment_operating_hours"].clip(0.0, 24.0)

    # Reconcile subsystem electricity with total electricity_kwh (prevent double counting or drift)
    subsystem_sum = df[SUBSYSTEM_COLS].sum(axis=1)
    diff = (df["electricity_kwh"] - subsystem_sum).abs()
    mismatch_count = int((diff > 0.5).sum())
    if mismatch_count > 0:
        warnings.append(
            f"Adjusted electricity_kwh on {mismatch_count} row(s) where total differed from subsystem sum by >0.5 kWh."
        )
        df["electricity_kwh"] = subsystem_sum.round(2)

    # Handle optional ground-truth columns cleanly
    if "is_anomaly_gt" in df.columns:
        df["is_anomaly_gt"] = df["is_anomaly_gt"].astype(str).str.lower().isin(["true", "1", "yes"])
    else:
        df["is_anomaly_gt"] = False

    if "anomaly_type_gt" not in df.columns:
        df["anomaly_type_gt"] = ""
    else:
        df["anomaly_type_gt"] = df["anomaly_type_gt"].fillna("").astype(str)

    if len(df) < 24:
        errors.append(f"At least 24 valid hourly records are required after cleaning (found {len(df)}).")

    penalty = (
        (invalid_ts_count / max(1, initial_rows)) * 30.0
        + (duplicate_count / max(1, initial_rows)) * 15.0
        + (missing_values_total / max(1, initial_rows * len(numeric_cols))) * 35.0
        + (mismatch_count / max(1, len(df))) * 15.0
    )
    quality_score = round(float(np.clip(100.0 - penalty, 0.0, 100.0)), 2)

    quality_report = {
        "initial_rows": initial_rows,
        "valid_rows": len(df),
        "invalid_timestamps_dropped": invalid_ts_count,
        "duplicates_removed": duplicate_count,
        "missing_cells_imputed": missing_values_total,
        "subsystem_reconciliation_adjustments": mismatch_count,
        "quality_score": quality_score,
        "warnings": warnings,
    }

    return ValidationResult(
        df=df,
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        quality_score=quality_score,
        quality_report=quality_report,
    )
