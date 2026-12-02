"""Efficiency Assessment Engine for SmartTower AI.

Calculates proposed baseline-relative operational efficiency indicators for:
- Electricity consumption
- Water consumption
- Equipment subsystems (diagnostic dimension; overlaps with total electricity)
- Weighted Overall Building Efficiency Score

Note: Explicitly labelled as a proposed baseline-relative operational efficiency
indicator, not an official green-building certification (e.g., LEED/IGBC/BEE).
"""
from datetime import datetime
from typing import Any, Dict, List

import numpy as np
import pandas as pd


EQUIPMENT_SPEC = [
    ("hvac", "HVAC System", "hvac_kwh", "expected_hvac_kwh"),
    ("lighting", "Lighting System", "lighting_kwh", "expected_lighting_kwh"),
    ("elevator", "Elevators", "elevator_kwh", "expected_elevator_kwh"),
    ("pump", "Water Pumps", "pump_kwh", "expected_pump_kwh"),
    ("ventilation", "Ventilation System", "ventilation_kwh", "expected_ventilation_kwh"),
    ("other", "Other Equipment", "other_equipment_kwh", "expected_other_kwh"),
]


def compute_resource_efficiency_score(actual: float, expected: float) -> Dict[str, Any]:
    """Apply min(100, (Expected / Actual) * 100) with explicit zero/missing guards."""
    if expected <= 0 and actual <= 0:
        return {"score": 100.0, "status": "idle_verified", "note": "Both actual and expected consumption are zero."}
    if expected > 0 and actual <= 0:
        # Guard: Do NOT automatically assign 100% if expected demand > 0 but meter reads zero
        return {
            "score": 0.0,
            "status": "verify_meter_or_outage",
            "note": "Actual consumption is zero despite positive expected demand; verify meter telemetry or outage.",
        }
    score = min(100.0, (expected / actual) * 100.0)
    return {"score": round(float(score), 2), "status": "computed", "note": "Baseline-relative operational ratio."}


def assess_building_efficiency(
    merged_df: pd.DataFrame,
    total_area_sqm: float,
    electricity_tariff_inr: float,
    water_tariff_inr: float,
    weight_electricity: float = 0.50,
    weight_water: float = 0.25,
    weight_equipment: float = 0.25,
) -> Dict[str, Any]:
    """Compute aggregated period efficiency scores, intensities, and avoidable cost."""
    total_weight = round(weight_electricity + weight_water + weight_equipment, 4)
    if abs(total_weight - 1.0) > 0.01:
        raise ValueError(f"Scoring weights must sum to 1.0 (received {total_weight}).")

    if merged_df.empty:
        raise ValueError("No records found for the selected assessment period.")

    df = merged_df.sort_values("timestamp").reset_index(drop=True)
    period_start: datetime = pd.to_datetime(df["timestamp"].iloc[0]).to_pydatetime()
    period_end: datetime = pd.to_datetime(df["timestamp"].iloc[-1]).to_pydatetime()

    expected_hours = max(1, int((period_end - period_start).total_seconds() // 3600) + 1)
    data_coverage_pct = round(min(100.0, (len(df) / expected_hours) * 100.0), 2)
    confidence_level = "high" if data_coverage_pct >= 90.0 else ("medium" if data_coverage_pct >= 65.0 else "low")

    total_actual_elec = float(df["electricity_kwh"].sum())
    total_expected_elec = float(df["expected_electricity_kwh"].sum())
    excess_elec = float(np.maximum(0.0, df["electricity_kwh"] - df["expected_electricity_kwh"]).sum())

    total_actual_water = float(df["water_litres"].sum())
    total_expected_water = float(df["expected_water_litres"].sum())
    excess_water = float(np.maximum(0.0, df["water_litres"] - df["expected_water_litres"]).sum())

    elec_res = compute_resource_efficiency_score(total_actual_elec, total_expected_elec)
    water_res = compute_resource_efficiency_score(total_actual_water, total_expected_water)

    equipment_scores: Dict[str, Any] = {}
    equip_score_values: List[float] = []
    for key, label, actual_col, exp_col in EQUIPMENT_SPEC:
        act_sum = float(df[actual_col].sum())
        exp_sum = float(df[exp_col].sum())
        exc_sum = float(np.maximum(0.0, df[actual_col] - df[exp_col]).sum())
        res = compute_resource_efficiency_score(act_sum, exp_sum)
        equipment_scores[key] = {
            "label": label,
            "actual_kwh": round(act_sum, 2),
            "expected_kwh": round(exp_sum, 2),
            "excess_kwh": round(exc_sum, 2),
            "score": res["score"],
            "status": res["status"],
        }
        equip_score_values.append(res["score"])

    equipment_score = round(float(np.mean(equip_score_values)), 2) if equip_score_values else 0.0
    overall_score = round(
        (weight_electricity * elec_res["score"])
        + (weight_water * water_res["score"])
        + (weight_equipment * equipment_score),
        2,
    )

    eui = round(total_actual_elec / max(1.0, total_area_sqm), 3)
    wui = round(total_actual_water / max(1.0, total_area_sqm), 3)

    # Avoidable cost uses total electricity excess + water excess ONLY (no double counting of equipment kWh)
    avoidable_cost_inr = round(
        (excess_elec * electricity_tariff_inr) + (excess_water * water_tariff_inr),
        2,
    )

    methodology_note = (
        "Proposed baseline-relative operational efficiency indicator (not an official building certification). "
        "Note: Equipment Efficiency (25% default weight) overlaps with Total Electricity consumption and is included "
        "as a diagnostic subsystem performance dimension; avoidable cost is computed strictly from total electricity "
        "and total water excess to prevent double counting."
    )

    return {
        "period_start": period_start,
        "period_end": period_end,
        "electricity_score": elec_res["score"],
        "water_score": water_res["score"],
        "equipment_score": equipment_score,
        "overall_score": overall_score,
        "total_actual_electricity_kwh": round(total_actual_elec, 2),
        "total_expected_electricity_kwh": round(total_expected_elec, 2),
        "excess_electricity_kwh": round(excess_elec, 2),
        "total_actual_water_litres": round(total_actual_water, 2),
        "total_expected_water_litres": round(total_expected_water, 2),
        "excess_water_litres": round(excess_water, 2),
        "eui_kwh_per_sqm": eui,
        "wui_litres_per_sqm": wui,
        "potential_avoidable_cost_inr": avoidable_cost_inr,
        "data_coverage_pct": data_coverage_pct,
        "confidence_level": confidence_level,
        "weights_used": {
            "electricity": weight_electricity,
            "water": weight_water,
            "equipment": weight_equipment,
        },
        "equipment_scores": equipment_scores,
        "methodology_note": methodology_note,
    }
