"""Evidence-based Optimisation Recommendation Engine and Savings Calculator."""
from typing import Any, Dict, List

import numpy as np
import pandas as pd


SCENARIO_FRACTIONS = {
    "low": 0.45,
    "medium": 0.65,
    "high": 0.85,
}


def generate_recommendations(
    merged_df: pd.DataFrame,
    anomalies: List[Dict[str, Any]],
    electricity_tariff_inr: float,
    water_tariff_inr: float,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    max_occupancy: int = 1500,
    recoverable_fraction: float = 0.65,
) -> List[Dict[str, Any]]:
    """Generate actionable, operator-reviewed recommendations backed by observed residuals and anomalies.

    Prevents double counting by bounding total subsystem electricity recoverable savings to the
    aggregate building electricity excess.
    """
    if merged_df.empty:
        return []

    df = merged_df.copy()
    ts = pd.to_datetime(df["timestamp"])
    hour = ts.dt.hour
    is_weekend = ts.dt.dayofweek >= 5
    is_working = (hour >= operating_start_hour) & (hour < operating_end_hour) & (~is_weekend)
    occ_ratio = df["occupancy"] / float(max(1, max_occupancy))

    total_elec_excess = float(np.maximum(0.0, df["electricity_kwh"] - df["expected_electricity_kwh"]).sum())
    total_water_excess = float(np.maximum(0.0, df["water_litres"] - df["expected_water_litres"]).sum())

    # Helper to count anomalies per equipment
    anom_counts: Dict[str, int] = {}
    for a in anomalies:
        eq = a.get("affected_equipment", "")
        anom_counts[eq] = anom_counts.get(eq, 0) + 1

    raw_recs: List[Dict[str, Any]] = []

    # 1. HVAC Rule: Excess HVAC during off-hours or low occupancy
    hvac_excess_all = float(np.maximum(0.0, df["hvac_kwh"] - df["expected_hvac_kwh"]).sum())
    hvac_low_occ_mask = (~is_working) | (occ_ratio < 0.25)
    hvac_low_occ_excess = float(
        np.maximum(0.0, df.loc[hvac_low_occ_mask, "hvac_kwh"] - df.loc[hvac_low_occ_mask, "expected_hvac_kwh"]).sum()
    )
    if hvac_excess_all > 100.0:
        rec_kwh = hvac_excess_all * recoverable_fraction
        raw_recs.append(
            {
                "category": "energy",
                "affected_equipment": "HVAC System",
                "identified_problem": "Excess HVAC energy draw during off-hours and low-occupancy cooling periods.",
                "supporting_evidence": (
                    f"Detected {hvac_excess_all:,.1f} kWh total HVAC excess ({hvac_low_occ_excess:,.1f} kWh during "
                    f"low-occupancy/non-working hours) across {anom_counts.get('HVAC System', 0)} flagged HVAC anomalies."
                ),
                "possible_root_cause": "Chillers or AHUs running outside scheduled hours, static setpoint deadbands, or fouled heat-exchanger coils.",
                "recommended_action": (
                    "Review BMS HVAC start/stop schedules, widen unoccupied setpoint deadbands within comfort/ASHRAE limits, "
                    "and inspect chiller coils and air filters (operator approval required)."
                ),
                "priority": "critical" if hvac_excess_all > 800 else "high",
                "raw_elec_kwh": rec_kwh,
                "raw_water_litres": 0.0,
                "confidence": "high",
                "difficulty": "low",
            }
        )

    # 2. Lighting Rule: High lighting load during unoccupied periods
    light_excess_all = float(np.maximum(0.0, df["lighting_kwh"] - df["expected_lighting_kwh"]).sum())
    light_unocc_excess = float(
        np.maximum(0.0, df.loc[~is_working, "lighting_kwh"] - df.loc[~is_working, "expected_lighting_kwh"]).sum()
    )
    if light_excess_all > 40.0 or light_unocc_excess > 25.0:
        rec_kwh = max(light_excess_all, light_unocc_excess) * recoverable_fraction
        raw_recs.append(
            {
                "category": "scheduling",
                "affected_equipment": "Lighting System",
                "identified_problem": "Elevated lighting load detected during unoccupied and after-hours intervals.",
                "supporting_evidence": (
                    f"Observed {light_unocc_excess:,.1f} kWh excess lighting outside working hours "
                    f"({light_excess_all:,.1f} kWh overall) with {anom_counts.get('Lighting System', 0)} anomalies."
                ),
                "possible_root_cause": "Manual floor overrides left active after 8 PM or non-responsive occupancy/daylight sensors.",
                "recommended_action": (
                    "Enable zone-level occupancy sensor auto-off sweeps after operating hours and recalibrate daylight harvesting controls."
                ),
                "priority": "high" if light_unocc_excess > 180 else "medium",
                "raw_elec_kwh": rec_kwh,
                "raw_water_litres": 0.0,
                "confidence": "high",
                "difficulty": "low",
            }
        )

    # 3. Water Rule: Abnormal overnight water flow
    water_off_excess = float(
        np.maximum(0.0, df.loc[~is_working, "water_litres"] - df.loc[~is_working, "expected_water_litres"]).sum()
    )
    if total_water_excess > 500.0 or water_off_excess > 300.0:
        rec_water = total_water_excess * recoverable_fraction
        raw_recs.append(
            {
                "category": "water",
                "affected_equipment": "Water System",
                "identified_problem": "Persistent abnormal water consumption during non-working overnight intervals.",
                "supporting_evidence": (
                    f"Detected {total_water_excess:,.0f} L total water excess ({water_off_excess:,.0f} L during off-hours) "
                    f"across {anom_counts.get('Water System', 0)} water anomaly events."
                ),
                "possible_root_cause": "Potential pipeline/fixture leak, stuck overhead tank float valve, or cooling-tower blowdown drift.",
                "recommended_action": (
                    "Schedule physical inspection of riser isolation valves, restroom fixtures, and overhead tank float switches for potential leakage."
                ),
                "priority": "critical" if water_off_excess > 5000 else "high",
                "raw_elec_kwh": 0.0,
                "raw_water_litres": rec_water,
                "confidence": "high",
                "difficulty": "medium",
            }
        )

    # 4. Water Pumps Rule
    pump_excess = float(np.maximum(0.0, df["pump_kwh"] - df["expected_pump_kwh"]).sum())
    if pump_excess > 40.0:
        rec_kwh = pump_excess * recoverable_fraction
        raw_recs.append(
            {
                "category": "maintenance",
                "affected_equipment": "Water Pumps",
                "identified_problem": "Pump electricity demand exceeds expected operational baseline.",
                "supporting_evidence": (
                    f"Pump subsystem recorded {pump_excess:,.1f} kWh above expected demand with "
                    f"{anom_counts.get('Water Pumps', 0)} abnormal intervals."
                ),
                "possible_root_cause": "Increased discharge head from clogged strainers, pressure bypass leakage, or sub-optimal VFD staging.",
                "recommended_action": (
                    "Inspect pump strainers, discharge pressure setpoints, check valves, and hydro-pneumatic booster VFD schedules."
                ),
                "priority": "high" if pump_excess > 220 else "medium",
                "raw_elec_kwh": rec_kwh,
                "raw_water_litres": 0.0,
                "confidence": "medium",
                "difficulty": "medium",
            }
        )

    # 5. Elevators Rule
    elev_excess = float(np.maximum(0.0, df["elevator_kwh"] - df["expected_elevator_kwh"]).sum())
    if elev_excess > 35.0:
        rec_kwh = elev_excess * recoverable_fraction
        raw_recs.append(
            {
                "category": "maintenance",
                "affected_equipment": "Elevators",
                "identified_problem": "Elevator electricity consumption exceeds occupancy-adjusted baseline.",
                "supporting_evidence": (
                    f"Elevator bank exceeded expected consumption by {elev_excess:,.1f} kWh "
                    f"({anom_counts.get('Elevators', 0)} flagged events)."
                ),
                "possible_root_cause": "High standby/cabin auxiliary draw, unoptimised group dispatch zoning, or drive friction.",
                "recommended_action": (
                    "Inspect elevator standby sleep mode, review peak/off-peak group dispatch zoning, and schedule preventive drive maintenance."
                ),
                "priority": "medium",
                "raw_elec_kwh": rec_kwh,
                "raw_water_litres": 0.0,
                "confidence": "medium",
                "difficulty": "medium",
            }
        )

    # 6. Ventilation Rule
    vent_excess = float(np.maximum(0.0, df["ventilation_kwh"] - df["expected_ventilation_kwh"]).sum())
    if vent_excess > 35.0:
        rec_kwh = vent_excess * recoverable_fraction
        raw_recs.append(
            {
                "category": "energy",
                "affected_equipment": "Ventilation System",
                "identified_problem": "Ventilation fan load remains above baseline under comparable occupancy and humidity.",
                "supporting_evidence": (
                    f"Ventilation exceeded predicted demand by {vent_excess:,.1f} kWh across the assessment window."
                ),
                "possible_root_cause": "Constant air volume operation during partial occupancy or uncalibrated outdoor-air dampers.",
                "recommended_action": (
                    "Audit CO2-based demand-controlled ventilation modulation while preserving required indoor air quality and safety standards."
                ),
                "priority": "medium" if vent_excess > 120 else "low",
                "raw_elec_kwh": rec_kwh,
                "raw_water_litres": 0.0,
                "confidence": "medium",
                "difficulty": "medium",
            }
        )

    # Prevent double counting: scale down electricity savings proportionally if sum exceeds building excess cap
    max_recoverable_elec = total_elec_excess * recoverable_fraction
    sum_raw_elec = sum(r["raw_elec_kwh"] for r in raw_recs)
    elec_scale = min(1.0, max_recoverable_elec / sum_raw_elec) if sum_raw_elec > 0 else 1.0

    max_recoverable_water = total_water_excess * recoverable_fraction
    sum_raw_water = sum(r["raw_water_litres"] for r in raw_recs)
    water_scale = min(1.0, max_recoverable_water / sum_raw_water) if sum_raw_water > 0 else 1.0

    final_recs: List[Dict[str, Any]] = []
    for r in raw_recs:
        elec_sav = round(r["raw_elec_kwh"] * elec_scale, 2)
        water_sav = round(r["raw_water_litres"] * water_scale, 2)
        fin_sav = round((elec_sav * electricity_tariff_inr) + (water_sav * water_tariff_inr), 2)
        final_recs.append(
            {
                "category": r["category"],
                "affected_equipment": r["affected_equipment"],
                "identified_problem": r["identified_problem"],
                "supporting_evidence": r["supporting_evidence"],
                "possible_root_cause": r["possible_root_cause"],
                "recommended_action": r["recommended_action"],
                "priority": r["priority"],
                "estimated_electricity_savings_kwh": elec_sav,
                "estimated_water_savings_litres": water_sav,
                "estimated_financial_savings_inr": fin_sav,
                "confidence": r["confidence"],
                "difficulty": r["difficulty"],
                "status": "open",
            }
        )

    final_recs.sort(key=lambda x: x["estimated_financial_savings_inr"], reverse=True)
    return final_recs


def compute_savings_scenarios(
    excess_electricity_kwh: float,
    excess_water_litres: float,
    electricity_tariff_inr: float,
    water_tariff_inr: float,
    custom_fraction: float | None = None,
) -> Dict[str, Any]:
    """Compute Low / Medium / High (and optional custom) recoverable savings scenarios."""
    scenarios: Dict[str, Any] = {}
    for name, frac in SCENARIO_FRACTIONS.items():
        rec_elec = round(excess_electricity_kwh * frac, 2)
        rec_water = round(excess_water_litres * frac, 2)
        elec_inr = round(rec_elec * electricity_tariff_inr, 2)
        water_inr = round(rec_water * water_tariff_inr, 2)
        scenarios[name] = {
            "recoverable_fraction": frac,
            "recoverable_electricity_kwh": rec_elec,
            "recoverable_water_litres": rec_water,
            "electricity_savings_inr": elec_inr,
            "water_savings_inr": water_inr,
            "total_savings_inr": round(elec_inr + water_inr, 2),
        }

    if custom_fraction is not None:
        rec_elec = round(excess_electricity_kwh * custom_fraction, 2)
        rec_water = round(excess_water_litres * custom_fraction, 2)
        elec_inr = round(rec_elec * electricity_tariff_inr, 2)
        water_inr = round(rec_water * water_tariff_inr, 2)
        scenarios["custom"] = {
            "recoverable_fraction": custom_fraction,
            "recoverable_electricity_kwh": rec_elec,
            "recoverable_water_litres": rec_water,
            "electricity_savings_inr": elec_inr,
            "water_savings_inr": water_inr,
            "total_savings_inr": round(elec_inr + water_inr, 2),
        }

    return {
        "note": "Estimated recoverable savings based on ML baseline residuals (not verified post-retrofit meter savings).",
        "scenarios": scenarios,
    }
