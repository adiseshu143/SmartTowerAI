"""Reproducible synthetic commercial tower dataset generator.

Generates hourly operational and resource consumption records for a commercial tower
using a fixed random seed (default 42). Clearly labels all records as synthetic and
retains separate ground-truth anomaly columns for evaluation only.
"""
from datetime import datetime, timedelta
from typing import Tuple

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = [
    "timestamp",
    "building_id",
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


def generate_synthetic_tower_dataset(
    building_id: int = 1,
    days: int = 90,
    seed: int = 42,
    max_occupancy: int = 1500,
    operating_start_hour: int = 8,
    operating_end_hour: int = 20,
    start_date: datetime | None = None,
) -> Tuple[pd.DataFrame, dict]:
    """Generate `days * 24` hourly records with realistic patterns and 6 injected anomaly types."""
    rng = np.random.default_rng(seed)
    n_hours = days * 24

    if start_date is None:
        # End near current date minus 1 day so recent windows look realistic
        base_end = datetime(2026, 11, 30, 23, 0, 0)
        start_date = base_end - timedelta(hours=n_hours - 1)

    timestamps = [start_date + timedelta(hours=i) for i in range(n_hours)]

    rows = []
    injected_counts = {
        "hvac_off_hours": 0,
        "hvac_excess_low_occ": 0,
        "water_overnight_leak": 0,
        "lighting_empty_floor": 0,
        "pump_degradation": 0,
        "elevator_standby_spike": 0,
    }

    for idx, ts in enumerate(timestamps):
        hour = ts.hour
        dow = ts.weekday()  # 0=Mon .. 6=Sun
        is_weekend = dow >= 5
        is_working = (operating_start_hour <= hour < operating_end_hour) and not is_weekend

        # Outdoor weather simulation (Hyderabad-like diurnal & gentle seasonal drift)
        day_progress = idx / 24.0
        seasonal_offset = 2.2 * np.sin(2.0 * np.pi * day_progress / 90.0)
        diurnal_temp = 5.5 * np.sin(2.0 * np.pi * (hour - 9) / 24.0)
        outdoor_temp = float(np.clip(29.0 + seasonal_offset + diurnal_temp + rng.normal(0, 0.9), 18.0, 42.0))

        # Relative humidity inversely linked to diurnal temperature
        humidity = float(np.clip(58.0 - 10.0 * np.sin(2.0 * np.pi * (hour - 9) / 24.0) + rng.normal(0, 3.5), 25.0, 90.0))

        # Occupancy profile
        if not is_weekend:
            if operating_start_hour <= hour < operating_end_hour:
                # Smooth bell curve around midday with slight lunch dip
                center = (operating_start_hour + operating_end_hour) / 2.0
                norm_occ = np.exp(-0.5 * ((hour - center) / 3.4) ** 2)
                lunch_dip = 0.88 if hour == 13 else 1.0
                occupancy = int(np.clip(max_occupancy * (0.28 + 0.64 * norm_occ) * lunch_dip + rng.normal(0, 35), 40, max_occupancy))
            elif hour in (operating_start_hour - 1, operating_end_hour):
                occupancy = int(np.clip(max_occupancy * 0.08 + rng.normal(0, 15), 10, max_occupancy))
            else:
                # Security & night maintenance crew
                occupancy = int(np.clip(18 + rng.normal(0, 5), 5, 45))
        else:
            if 10 <= hour <= 16:
                occupancy = int(np.clip(max_occupancy * 0.09 + rng.normal(0, 18), 15, 240))
            else:
                occupancy = int(np.clip(12 + rng.normal(0, 4), 4, 30))

        occ_ratio = occupancy / float(max_occupancy)

        # Indoor temperature tracks setpoint (~23.5 C when occupied, drifts slightly at night)
        if is_working:
            indoor_temp = float(np.clip(23.2 + 0.06 * (outdoor_temp - 28.0) + 0.6 * occ_ratio + rng.normal(0, 0.3), 21.0, 26.5))
        else:
            indoor_temp = float(np.clip(25.0 + 0.14 * (outdoor_temp - 26.0) + rng.normal(0, 0.4), 22.0, 29.5))

        # Equipment operating hours in this 1-hour interval
        equip_hours = float(np.clip((0.95 if is_working else 0.25) + rng.normal(0, 0.04), 0.1, 1.0))

        # Baseline subsystem electricity consumption (kWh)
        cooling_delta = max(0.0, outdoor_temp - 21.0)
        if is_working:
            hvac_kwh = 95.0 + 9.2 * cooling_delta + 88.0 * occ_ratio + rng.normal(0, 6.0)
            lighting_kwh = 38.0 + 52.0 * min(1.0, occ_ratio * 1.25) + rng.normal(0, 2.5)
            elevator_kwh = 16.0 + 48.0 * occ_ratio + (10.0 if hour in (9, 13, 18) else 0.0) + rng.normal(0, 2.2)
            pump_kwh = 14.0 + 22.0 * occ_ratio + rng.normal(0, 1.4)
            ventilation_kwh = 22.0 + 30.0 * occ_ratio + 0.15 * humidity + rng.normal(0, 1.8)
            other_kwh = 28.0 + 42.0 * occ_ratio + rng.normal(0, 2.4)
        else:
            hvac_kwh = 18.0 + 1.4 * cooling_delta + rng.normal(0, 1.8)
            lighting_kwh = 11.0 + 8.0 * occ_ratio + rng.normal(0, 1.0)
            elevator_kwh = 4.5 + 14.0 * occ_ratio + rng.normal(0, 0.8)
            pump_kwh = 5.5 + 8.0 * occ_ratio + rng.normal(0, 0.7)
            ventilation_kwh = 7.0 + 10.0 * occ_ratio + rng.normal(0, 0.9)
            other_kwh = 14.0 + 12.0 * occ_ratio + rng.normal(0, 1.2)

        # Baseline water consumption (litres)
        if is_working:
            water_litres = 420.0 + 3400.0 * occ_ratio + 18.0 * cooling_delta + rng.normal(0, 110.0)
        else:
            water_litres = 85.0 + 650.0 * occ_ratio + rng.normal(0, 20.0)

        # Clamp normal baselines
        hvac_kwh = max(5.0, hvac_kwh)
        lighting_kwh = max(3.0, lighting_kwh)
        elevator_kwh = max(1.5, elevator_kwh)
        pump_kwh = max(2.0, pump_kwh)
        ventilation_kwh = max(2.5, ventilation_kwh)
        other_kwh = max(5.0, other_kwh)
        water_litres = max(25.0, water_litres)

        # Inject controlled, deterministic operational anomalies in the last ~65% of the timeline
        # so the chronological training slice stays predominantly normal while val/test have realistic faults.
        is_anom = False
        anom_type = None
        day_idx = idx // 24

        # Scenario 1: HVAC running full load during non-working night hours (Days 35, 52, 71, 82)
        if day_idx in (35, 52, 71, 82) and hour in (0, 1, 2, 3, 4) and not is_working:
            hvac_kwh *= 4.8
            equip_hours = 1.0
            is_anom = True
            anom_type = "hvac_off_hours"
            injected_counts[anom_type] += 1

        # Scenario 2: Excessive HVAC cooling during low-occupancy weekend afternoons (Days 41, 62, 76)
        elif day_idx in (41, 62, 76) and is_weekend and 11 <= hour <= 16:
            hvac_kwh *= 2.85
            indoor_temp = max(19.0, indoor_temp - 3.2)
            is_anom = True
            anom_type = "hvac_excess_low_occ"
            injected_counts[anom_type] += 1

        # Scenario 3: Unexpected overnight water consumption / potential leak (Days 46, 58, 79, 86)
        elif day_idx in (46, 58, 79, 86) and hour in (1, 2, 3, 4, 5):
            water_litres += 1650.0 + float(rng.uniform(150, 450))
            pump_kwh *= 2.4
            is_anom = True
            anom_type = "water_overnight_leak"
            injected_counts[anom_type] += 1

        # Scenario 4: Lighting left on in empty office floors after hours (Days 38, 60, 74, 84)
        elif day_idx in (38, 60, 74, 84) and hour in (21, 22, 23):
            lighting_kwh *= 4.2
            is_anom = True
            anom_type = "lighting_empty_floor"
            injected_counts[anom_type] += 1

        # Scenario 5: Pump energy spike / impeller or pressure valve inefficiency (Days 49, 67, 81)
        elif day_idx in (49, 67, 81) and 10 <= hour <= 15:
            pump_kwh *= 2.9
            is_anom = True
            anom_type = "pump_degradation"
            injected_counts[anom_type] += 1

        # Scenario 6: Abnormal elevator consumption / standby spike (Days 55, 69, 85)
        elif day_idx in (55, 69, 85) and 11 <= hour <= 14:
            elevator_kwh *= 2.5
            is_anom = True
            anom_type = "elevator_standby_spike"
            injected_counts[anom_type] += 1

        # Round components and compute exact reconciled electricity total
        hvac_kwh = round(float(hvac_kwh), 2)
        lighting_kwh = round(float(lighting_kwh), 2)
        elevator_kwh = round(float(elevator_kwh), 2)
        pump_kwh = round(float(pump_kwh), 2)
        ventilation_kwh = round(float(ventilation_kwh), 2)
        other_kwh = round(float(other_kwh), 2)
        total_elec = round(hvac_kwh + lighting_kwh + elevator_kwh + pump_kwh + ventilation_kwh + other_kwh, 2)

        rows.append(
            {
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "building_id": building_id,
                "occupancy": occupancy,
                "outdoor_temperature_c": round(outdoor_temp, 2),
                "indoor_temperature_c": round(indoor_temp, 2),
                "humidity_percent": round(humidity, 2),
                "electricity_kwh": total_elec,
                "water_litres": round(float(water_litres), 2),
                "hvac_kwh": hvac_kwh,
                "lighting_kwh": lighting_kwh,
                "elevator_kwh": elevator_kwh,
                "pump_kwh": pump_kwh,
                "ventilation_kwh": ventilation_kwh,
                "other_equipment_kwh": other_kwh,
                "equipment_operating_hours": round(equip_hours, 2),
                "is_anomaly_gt": is_anom,
                "anomaly_type_gt": anom_type if anom_type else "",
            }
        )

    df = pd.DataFrame(rows)
    summary = {
        "row_count": len(df),
        "days": days,
        "seed": seed,
        "is_synthetic": True,
        "total_injected_anomalies": int(df["is_anomaly_gt"].sum()),
        "injected_breakdown": injected_counts,
        "start_timestamp": df["timestamp"].iloc[0],
        "end_timestamp": df["timestamp"].iloc[-1],
    }
    return df, summary
