"""Isolation Forest + prediction residual anomaly detection engine."""
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


SUBSYSTEM_MAP = [
    ("hvac_kwh", "expected_hvac_kwh", "HVAC System", "kWh"),
    ("lighting_kwh", "expected_lighting_kwh", "Lighting System", "kWh"),
    ("elevator_kwh", "expected_elevator_kwh", "Elevators", "kWh"),
    ("pump_kwh", "expected_pump_kwh", "Water Pumps", "kWh"),
    ("ventilation_kwh", "expected_ventilation_kwh", "Ventilation System", "kWh"),
    ("other_equipment_kwh", "expected_other_kwh", "Other Equipment", "kWh"),
]

CAUSE_GUIDANCE = {
    "HVAC System": (
        "Possible off-hours chiller/AHU operation, overly aggressive cooling setpoint, clogged filters, or scheduling drift.",
        "Inspect BMS HVAC schedules, chiller staging, damper positions, and filter differential pressure.",
    ),
    "Lighting System": (
        "Possible lighting circuits left energized in unoccupied zones or failed occupancy/daylight sensors.",
        "Audit zone lighting schedules, motion sensors, and after-hours override logs.",
    ),
    "Water System": (
        "Potential pipeline/fixture leak, stuck float valve, cooling tower makeup drift, or unscheduled tank filling.",
        "Check overnight sub-meter flow, restroom/riser isolation valves, and overhead tank float switches.",
    ),
    "Water Pumps": (
        "Possible pump cavitation, pressure-relief bypass, clogged strainer, or continuous booster operation.",
        "Inspect pump motor current, discharge pressure setpoints, VFD speed profile, and check valves.",
    ),
    "Elevators": (
        "Possible standby regenerative drive fault, inefficient group dispatch, or mechanical friction/counterweight imbalance.",
        "Review elevator group controller logs, standby power draw, and preventive maintenance checklist.",
    ),
    "Ventilation System": (
        "Possible fixed-speed AHU/exhaust fan running without demand-controlled modulation or stuck damper.",
        "Verify CO2/IAQ sensor calibration and VFD modulation schedules against ASHRAE ventilation targets.",
    ),
    "Other Equipment": (
        "Unexpected plug-load, UPS/server room cooling spike, or unscheduled auxiliary load.",
        "Inspect tenant floor distribution boards and sub-metered auxiliary feeders during this interval.",
    ),
}


def safe_deviation_pct(actual: float, expected: float) -> float:
    """Compute percentage deviation safely even if expected consumption approaches zero."""
    denom = max(expected, 1.0)
    return ((actual - expected) / denom) * 100.0


def build_anomaly_feature_matrix(
    df: pd.DataFrame,
    pred_df: pd.DataFrame,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
) -> pd.DataFrame:
    """Construct contextual + residual features for Isolation Forest."""
    ts = pd.to_datetime(df["timestamp"])
    hour = ts.dt.hour
    is_weekend = (ts.dt.dayofweek >= 5).astype(int)
    is_working = ((hour >= operating_start_hour) & (hour < operating_end_hour) & (is_weekend == 0)).astype(int)

    mat = pd.DataFrame(index=df.index)
    mat["is_working_hours"] = is_working
    mat["occupancy_rate"] = (df["occupancy"].astype(float) / float(max(1, max_occupancy))).clip(0.0, 1.5)
    mat["res_elec"] = df["electricity_kwh"].astype(float) - pred_df["expected_electricity_kwh"].astype(float)
    mat["res_water"] = df["water_litres"].astype(float) - pred_df["expected_water_litres"].astype(float)
    mat["res_hvac"] = df["hvac_kwh"].astype(float) - pred_df["expected_hvac_kwh"].astype(float)
    mat["res_lighting"] = df["lighting_kwh"].astype(float) - pred_df["expected_lighting_kwh"].astype(float)
    mat["res_pump"] = df["pump_kwh"].astype(float) - pred_df["expected_pump_kwh"].astype(float)
    mat["res_elevator"] = df["elevator_kwh"].astype(float) - pred_df["expected_elevator_kwh"].astype(float)
    mat["elec_ratio"] = df["electricity_kwh"].astype(float) / pred_df["expected_electricity_kwh"].clip(lower=1.0)
    mat["water_ratio"] = df["water_litres"].astype(float) / pred_df["expected_water_litres"].clip(lower=1.0)
    return mat


def fit_isolation_forest(
    train_df: pd.DataFrame,
    train_pred_df: pd.DataFrame,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
    contamination: float = 0.03,
    random_state: int = 42,
) -> Tuple[StandardScaler, IsolationForest]:
    """Fit Isolation Forest on normal-period contextual residuals."""
    mat = build_anomaly_feature_matrix(
        train_df,
        train_pred_df,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
        max_occupancy=max_occupancy,
    )
    scaler = StandardScaler()
    scaled = scaler.fit_transform(mat)
    iso = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
    )
    iso.fit(scaled)
    return scaler, iso


def detect_anomalies(
    df: pd.DataFrame,
    pred_df: pd.DataFrame,
    scaler: StandardScaler,
    iso_model: IsolationForest,
    deviation_threshold_pct: float = 20.0,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """Combine Isolation Forest scores with positive excess-residual thresholds."""
    mat = build_anomaly_feature_matrix(
        df,
        pred_df,
        operating_start_hour=operating_start_hour,
        operating_end_hour=operating_end_hour,
        max_occupancy=max_occupancy,
    )
    scaled = scaler.transform(mat)
    raw_scores = -iso_model.decision_function(scaled)  # Higher = more anomalous
    iso_flags = iso_model.predict(scaled) == -1

    detected: List[Dict[str, Any]] = []
    flagged_mask = np.zeros(len(df), dtype=bool)

    for idx in range(len(df)):
        row = df.iloc[idx]
        prow = pred_df.iloc[idx]

        # Evaluate water + subsystems to pinpoint primary driver
        candidates = []

        water_actual = float(row["water_litres"])
        water_exp = float(prow["expected_water_litres"])
        water_dev = safe_deviation_pct(water_actual, water_exp)
        water_excess = max(0.0, water_actual - water_exp)
        if water_excess > 120.0 and water_dev >= deviation_threshold_pct:
            candidates.append(("Water System", "water_overnight_or_spike", water_actual, water_exp, water_excess, water_dev, "Litres"))

        for actual_col, exp_col, label, unit in SUBSYSTEM_MAP:
            act_v = float(row[actual_col])
            exp_v = float(prow[exp_col])
            dev_v = safe_deviation_pct(act_v, exp_v)
            exc_v = max(0.0, act_v - exp_v)
            if exc_v > 6.0 and dev_v >= deviation_threshold_pct:
                candidates.append((label, f"{actual_col}_excess", act_v, exp_v, exc_v, dev_v, unit))

        elec_act = float(row["electricity_kwh"])
        elec_exp = float(prow["expected_electricity_kwh"])
        elec_dev = safe_deviation_pct(elec_act, elec_exp)
        elec_exc = max(0.0, elec_act - elec_exp)

        # Require either Isolation Forest flag + excess OR strong sustained residual spike (>35%)
        is_strong_residual = (elec_dev >= max(35.0, deviation_threshold_pct * 1.5) and elec_exc > 25.0) or (
            water_dev >= max(45.0, deviation_threshold_pct * 1.8) and water_excess > 250.0
        )
        has_candidate = len(candidates) > 0
        if not ((iso_flags[idx] and has_candidate) or is_strong_residual):
            continue

        flagged_mask[idx] = True

        if candidates:
            # Pick highest relative deviation candidate
            candidates.sort(key=lambda c: c[5], reverse=True)
            equip, anom_type, act_v, exp_v, exc_v, dev_v, unit = candidates[0]
        else:
            equip = "Total Electricity"
            anom_type = "electricity_residual_spike"
            act_v, exp_v, exc_v, dev_v, unit = elec_act, elec_exp, elec_exc, elec_dev, "kWh"

        # Assign severity based on deviation magnitude and operational impact
        if dev_v >= 120.0 or (equip == "Water System" and exc_v >= 1000.0):
            severity = "critical"
        elif dev_v >= 65.0:
            severity = "high"
        elif dev_v >= 35.0:
            severity = "medium"
        else:
            severity = "low"

        causes, investigation = CAUSE_GUIDANCE.get(
            equip,
            (
                "Consumption exceeded predicted operational baseline under observed occupancy and weather conditions.",
                "Inspect sub-meter logs and equipment operating schedule for this timestamp.",
            ),
        )

        # Normalize score cleanly to 0..1 range
        norm_score = float(np.clip(0.5 + raw_scores[idx] * 2.0, 0.05, 0.99))

        detected.append(
            {
                "timestamp": pd.to_datetime(row["timestamp"]).to_pydatetime(),
                "anomaly_type": anom_type,
                "affected_equipment": equip,
                "severity": severity,
                "anomaly_score": round(norm_score, 4),
                "actual_value": round(act_v, 2),
                "expected_value": round(exp_v, 2),
                "excess_value": round(exc_v, 2),
                "deviation_pct": round(dev_v, 2),
                "unit": unit,
                "possible_causes": causes,
                "suggested_investigation": investigation,
            }
        )

    return detected, flagged_mask
