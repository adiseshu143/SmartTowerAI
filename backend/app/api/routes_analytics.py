"""Overview, Electricity, Water, and Equipment Analytics REST endpoints."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Anomaly, Building, Recommendation


router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _get_building_and_df(
    db: Session,
    building_id: int,
    dataset_id: Optional[int],
    start_date: Optional[datetime],
    end_date: Optional[datetime],
):
    from app.services.pipeline_service import load_merged_predictions_df

    bldg = db.query(Building).filter(Building.id == building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    try:
        ds, run, df = load_merged_predictions_df(
            db,
            building_id=building_id,
            dataset_id=dataset_id,
            period_start=start_date.replace(tzinfo=None) if start_date else None,
            period_end=end_date.replace(tzinfo=None) if end_date else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if df.empty or "expected_electricity_kwh" not in df.columns:
        raise HTTPException(status_code=400, detail="No predictions found for selected range. Train ML models first.")
    return bldg, ds, run, df


@router.get("/overview")
def analytics_overview(
    building_id: int,
    dataset_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    import pandas as pd
    from app.services.efficiency_engine import assess_building_efficiency

    bldg, ds, run, df = _get_building_and_df(db, building_id, dataset_id, start_date, end_date)
    eff = assess_building_efficiency(
        merged_df=df,
        total_area_sqm=bldg.total_area_sqm,
        electricity_tariff_inr=bldg.electricity_tariff_inr,
        water_tariff_inr=bldg.water_tariff_inr,
        weight_electricity=bldg.weight_electricity,
        weight_water=bldg.weight_water,
        weight_equipment=bldg.weight_equipment,
    )

    work = df.copy()
    work["date"] = pd.to_datetime(work["timestamp"]).dt.strftime("%Y-%m-%d")
    daily = (
        work.groupby("date", as_index=False)
        .agg(
            actual_electricity_kwh=("electricity_kwh", "sum"),
            expected_electricity_kwh=("expected_electricity_kwh", "sum"),
            actual_water_litres=("water_litres", "sum"),
            expected_water_litres=("expected_water_litres", "sum"),
            avg_occupancy=("occupancy", "mean"),
        )
        .round(2)
    )

    anom_q = db.query(Anomaly).filter(Anomaly.building_id == building_id, Anomaly.dataset_id == ds.id)
    if start_date:
        anom_q = anom_q.filter(Anomaly.timestamp >= start_date.replace(tzinfo=None))
    if end_date:
        anom_q = anom_q.filter(Anomaly.timestamp <= end_date.replace(tzinfo=None))
    anomalies = anom_q.order_by(Anomaly.deviation_pct.desc()).all()

    recs = (
        db.query(Recommendation)
        .filter(Recommendation.building_id == building_id)
        .order_by(Recommendation.estimated_financial_savings_inr.desc())
        .limit(5)
        .all()
    )

    equip_totals = {
        "HVAC": round(float(df["hvac_kwh"].sum()), 2),
        "Lighting": round(float(df["lighting_kwh"].sum()), 2),
        "Elevators": round(float(df["elevator_kwh"].sum()), 2),
        "Water Pumps": round(float(df["pump_kwh"].sum()), 2),
        "Ventilation": round(float(df["ventilation_kwh"].sum()), 2),
        "Other": round(float(df["other_equipment_kwh"].sum()), 2),
    }

    return {
        "building": {
            "id": bldg.id,
            "name": bldg.name,
            "location": bldg.location,
            "is_demo_assumed": bldg.is_demo_assumed,
            "electricity_tariff_inr": bldg.electricity_tariff_inr,
            "water_tariff_inr": bldg.water_tariff_inr,
        },
        "dataset": {
            "id": ds.id,
            "name": ds.name,
            "is_synthetic": ds.is_synthetic,
            "random_seed": ds.random_seed,
            "row_count": len(df),
            "min_date": str(ds.start_timestamp)[:10] if ds.start_timestamp else None,
            "max_date": str(ds.end_timestamp)[:10] if ds.end_timestamp else None,
        },
        "model_version": run.version if run else None,
        "last_processed_at": run.trained_at.isoformat() if run else None,
        "efficiency": eff,
        "daily_series": daily.to_dict(orient="records"),
        "resource_distribution": [{"name": k, "value_kwh": v} for k, v in equip_totals.items()],
        "anomaly_summary": {
            "total": len(anomalies),
            "open": sum(1 for a in anomalies if a.status == "open"),
            "critical": sum(1 for a in anomalies if a.severity == "critical"),
            "high": sum(1 for a in anomalies if a.severity == "high"),
            "recent": [
                {
                    "id": a.id,
                    "timestamp": a.timestamp.isoformat(),
                    "affected_equipment": a.affected_equipment,
                    "severity": a.severity,
                    "deviation_pct": a.deviation_pct,
                    "actual_value": a.actual_value,
                    "expected_value": a.expected_value,
                    "unit": a.unit,
                    "status": a.status,
                }
                for a in anomalies[:6]
            ],
        },
        "top_recommendations": [
            {
                "id": r.id,
                "affected_equipment": r.affected_equipment,
                "priority": r.priority,
                "identified_problem": r.identified_problem,
                "recommended_action": r.recommended_action,
                "estimated_financial_savings_inr": r.estimated_financial_savings_inr,
                "status": r.status,
            }
            for r in recs
        ],
    }


@router.get("/electricity")
def analytics_electricity(
    building_id: int,
    dataset_id: Optional[int] = None,
    granularity: str = Query("daily", pattern="^(hourly|daily|weekly|monthly)$"),
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    import numpy as np
    import pandas as pd
    from app.services.efficiency_engine import EQUIPMENT_SPEC

    bldg, ds, _run, df = _get_building_and_df(db, building_id, dataset_id, start_date, end_date)
    work = df.copy()
    ts = pd.to_datetime(work["timestamp"])
    work["hour"] = ts.dt.hour

    if granularity == "hourly":
        work["bucket"] = ts.dt.strftime("%Y-%m-%d %H:00")
    elif granularity == "weekly":
        work["bucket"] = ts.dt.to_period("W").apply(lambda p: str(p.start_time.date()))
    elif granularity == "monthly":
        work["bucket"] = ts.dt.strftime("%Y-%m")
    else:
        work["bucket"] = ts.dt.strftime("%Y-%m-%d")

    trend = (
        work.groupby("bucket", as_index=False)
        .agg(
            actual_kwh=("electricity_kwh", "sum"),
            expected_kwh=("expected_electricity_kwh", "sum"),
            hvac_kwh=("hvac_kwh", "sum"),
            lighting_kwh=("lighting_kwh", "sum"),
            elevator_kwh=("elevator_kwh", "sum"),
            pump_kwh=("pump_kwh", "sum"),
            ventilation_kwh=("ventilation_kwh", "sum"),
            other_kwh=("other_equipment_kwh", "sum"),
        )
        .round(2)
    )
    if granularity == "hourly" and len(trend) > 240:
        trend = trend.tail(240)

    hourly_profile = (
        work.groupby("hour", as_index=False)
        .agg(
            avg_actual_kwh=("electricity_kwh", "mean"),
            avg_expected_kwh=("expected_electricity_kwh", "mean"),
            peak_kwh=("electricity_kwh", "max"),
        )
        .round(2)
    )

    total_actual = float(work["electricity_kwh"].sum())
    total_expected = float(work["expected_electricity_kwh"].sum())
    excess = float(np.maximum(0.0, work["electricity_kwh"] - work["expected_electricity_kwh"]).sum())
    peak_idx = work["electricity_kwh"].idxmax()
    peak_row = work.loc[peak_idx]

    return {
        "is_synthetic": ds.is_synthetic,
        "summary": {
            "total_actual_kwh": round(total_actual, 2),
            "total_expected_kwh": round(total_expected, 2),
            "excess_kwh": round(excess, 2),
            "eui_kwh_per_sqm": round(total_actual / max(1.0, bldg.total_area_sqm), 3),
            "peak_demand_kwh": round(float(peak_row["electricity_kwh"]), 2),
            "peak_timestamp": pd.to_datetime(peak_row["timestamp"]).isoformat(),
            "estimated_excess_cost_inr": round(excess * bldg.electricity_tariff_inr, 2),
        },
        "trend": trend.to_dict(orient="records"),
        "hourly_profile": hourly_profile.to_dict(orient="records"),
        "equipment_distribution": [
            {"name": label, "actual_kwh": round(float(work[a_col].sum()), 2), "expected_kwh": round(float(work[e_col].sum()), 2)}
            for _k, label, a_col, e_col in EQUIPMENT_SPEC
        ],
    }


@router.get("/water")
def analytics_water(
    building_id: int,
    dataset_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    import numpy as np
    import pandas as pd

    bldg, ds, _run, df = _get_building_and_df(db, building_id, dataset_id, start_date, end_date)
    work = df.copy()
    ts = pd.to_datetime(work["timestamp"])
    work["date"] = ts.dt.strftime("%Y-%m-%d")
    work["hour"] = ts.dt.hour
    work["is_overnight"] = (work["hour"] < bldg.operating_start_hour) | (work["hour"] >= bldg.operating_end_hour)

    daily = (
        work.groupby("date", as_index=False)
        .agg(
            actual_litres=("water_litres", "sum"),
            expected_litres=("expected_water_litres", "sum"),
        )
        .round(2)
    )

    overnight_df = work[work["is_overnight"]].copy()
    overnight_daily = (
        overnight_df.groupby("date", as_index=False)
        .agg(
            overnight_actual_litres=("water_litres", "sum"),
            overnight_expected_litres=("expected_water_litres", "sum"),
        )
        .round(2)
    )

    leak_alerts = (
        db.query(Anomaly)
        .filter(
            Anomaly.building_id == building_id,
            Anomaly.dataset_id == ds.id,
            Anomaly.affected_equipment == "Water System",
        )
        .order_by(Anomaly.deviation_pct.desc())
        .limit(15)
        .all()
    )

    total_water = float(work["water_litres"].sum())
    expected_water = float(work["expected_water_litres"].sum())
    excess_water = float(np.maximum(0.0, work["water_litres"] - work["expected_water_litres"]).sum())
    overnight_actual = float(overnight_df["water_litres"].sum())
    overnight_expected = float(overnight_df["expected_water_litres"].sum())
    total_occ_hours = max(1.0, float(work["occupancy"].sum()))
    num_days = max(1, work["date"].nunique())
    avg_daily_occ = max(1.0, float(work.groupby("date")["occupancy"].max().mean()))

    return {
        "is_synthetic": ds.is_synthetic,
        "summary": {
            "total_actual_litres": round(total_water, 2),
            "total_expected_litres": round(expected_water, 2),
            "excess_litres": round(excess_water, 2),
            "overnight_actual_litres": round(overnight_actual, 2),
            "overnight_expected_litres": round(overnight_expected, 2),
            "litres_per_occupant_day": round((total_water / num_days) / avg_daily_occ, 2),
            "wui_litres_per_sqm": round(total_water / max(1.0, bldg.total_area_sqm), 3),
            "potential_savings_litres": round(excess_water * 0.65, 2),
            "potential_savings_inr": round(excess_water * 0.65 * bldg.water_tariff_inr, 2),
            "occupancy_hours_sum": round(total_occ_hours, 1),
        },
        "daily_trend": daily.to_dict(orient="records"),
        "overnight_trend": overnight_daily.to_dict(orient="records"),
        "potential_leak_alerts": [
            {
                "id": a.id,
                "timestamp": a.timestamp.isoformat(),
                "severity": a.severity,
                "actual_litres": a.actual_value,
                "expected_litres": a.expected_value,
                "deviation_pct": a.deviation_pct,
                "status": a.status,
                "suggested_investigation": a.suggested_investigation,
            }
            for a in leak_alerts
        ],
    }


@router.get("/equipment")
def analytics_equipment(
    building_id: int,
    dataset_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    import pandas as pd
    from app.services.efficiency_engine import EQUIPMENT_SPEC, assess_building_efficiency

    bldg, ds, _run, df = _get_building_and_df(db, building_id, dataset_id, start_date, end_date)
    eff = assess_building_efficiency(
        merged_df=df,
        total_area_sqm=bldg.total_area_sqm,
        electricity_tariff_inr=bldg.electricity_tariff_inr,
        water_tariff_inr=bldg.water_tariff_inr,
        weight_electricity=bldg.weight_electricity,
        weight_water=bldg.weight_water,
        weight_equipment=bldg.weight_equipment,
    )

    work = df.copy()
    work["date"] = pd.to_datetime(work["timestamp"]).dt.strftime("%Y-%m-%d")
    total_op_hours = round(float(work["equipment_operating_hours"].sum()), 1)

    anomalies = (
        db.query(Anomaly)
        .filter(Anomaly.building_id == building_id, Anomaly.dataset_id == ds.id)
        .all()
    )
    recs = db.query(Recommendation).filter(Recommendation.building_id == building_id).all()

    items = []
    for key, label, actual_col, exp_col in EQUIPMENT_SPEC:
        eq_score = eff["equipment_scores"][key]
        daily = (
            work.groupby("date", as_index=False)
            .agg(actual=(actual_col, "sum"), expected=(exp_col, "sum"))
            .round(2)
        )
        eq_anoms = [a for a in anomalies if a.affected_equipment == label]
        eq_recs = [r for r in recs if r.affected_equipment == label]
        items.append(
            {
                "key": key,
                "label": label,
                "actual_kwh": eq_score["actual_kwh"],
                "expected_kwh": eq_score["expected_kwh"],
                "excess_kwh": eq_score["excess_kwh"],
                "efficiency_score": eq_score["score"],
                "operating_hours": total_op_hours,
                "anomaly_count": len(eq_anoms),
                "daily_trend": daily.to_dict(orient="records"),
                "recommendations": [
                    {
                        "id": r.id,
                        "priority": r.priority,
                        "recommended_action": r.recommended_action,
                        "estimated_financial_savings_inr": r.estimated_financial_savings_inr,
                    }
                    for r in eq_recs
                ],
            }
        )

    return {"is_synthetic": ds.is_synthetic, "equipment": items}
