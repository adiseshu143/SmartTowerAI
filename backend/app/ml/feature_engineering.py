"""Leakage-free feature engineering for SmartTower AI consumption prediction and clustering."""
from typing import List

import numpy as np
import pandas as pd


PREDICTION_FEATURES: List[str] = [
    "hour",
    "hour_sin",
    "hour_cos",
    "day_of_week",
    "is_weekend",
    "is_working_hours",
    "occupancy",
    "occupancy_rate",
    "outdoor_temperature_c",
    "indoor_temperature_c",
    "temp_diff_c",
    "cooling_degree_c",
    "humidity_percent",
    "equipment_operating_hours",
    "outdoor_temp_lag1",
    "occupancy_lag1",
    "occupancy_roll4",
]

CLUSTER_FEATURES: List[str] = [
    "hour",
    "is_weekend",
    "is_working_hours",
    "occupancy_rate",
    "outdoor_temperature_c",
    "electricity_kwh",
    "water_litres",
]


def engineer_prediction_features(
    df: pd.DataFrame,
    max_occupancy: int = 1500,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
) -> pd.DataFrame:
    """Create strictly causal exogenous + lagged environmental/occupancy features.

    IMPORTANT: Never uses current electricity_kwh, water_litres, subsystem kWh, or ground-truth
    anomaly labels as input features, preventing target/future leakage.
    """
    feat = pd.DataFrame(index=df.index)
    ts = pd.to_datetime(df["timestamp"])

    hour = ts.dt.hour
    dow = ts.dt.dayofweek
    is_weekend = (dow >= 5).astype(int)
    is_working = ((hour >= operating_start_hour) & (hour < operating_end_hour) & (is_weekend == 0)).astype(int)

    feat["hour"] = hour
    feat["hour_sin"] = np.sin(2.0 * np.pi * hour / 24.0)
    feat["hour_cos"] = np.cos(2.0 * np.pi * hour / 24.0)
    feat["day_of_week"] = dow
    feat["is_weekend"] = is_weekend
    feat["is_working_hours"] = is_working

    occ = df["occupancy"].astype(float)
    feat["occupancy"] = occ
    feat["occupancy_rate"] = (occ / float(max(1, max_occupancy))).clip(0.0, 1.5)

    out_t = df["outdoor_temperature_c"].astype(float)
    in_t = df["indoor_temperature_c"].astype(float)
    feat["outdoor_temperature_c"] = out_t
    feat["indoor_temperature_c"] = in_t
    feat["temp_diff_c"] = out_t - in_t
    feat["cooling_degree_c"] = (out_t - 21.0).clip(lower=0.0)
    feat["humidity_percent"] = df["humidity_percent"].astype(float)
    feat["equipment_operating_hours"] = df["equipment_operating_hours"].astype(float)

    # Strictly causal past lags of exogenous drivers (never target lags)
    feat["outdoor_temp_lag1"] = out_t.shift(1).bfill()
    feat["occupancy_lag1"] = occ.shift(1).bfill()
    feat["occupancy_roll4"] = occ.rolling(window=4, min_periods=1).mean()

    return feat[PREDICTION_FEATURES]
