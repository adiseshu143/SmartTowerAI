"""End-to-end backend orchestration service connecting DB, ML, Efficiency, and Recommendations."""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import (
    Anomaly,
    Building,
    ConsumptionRecord,
    Dataset,
    EfficiencyAssessment,
    Equipment,
    ModelRun,
    Prediction,
    Recommendation,
)

if TYPE_CHECKING:
    import pandas as pd


DEFAULT_EQUIPMENT = [
    ("Central Chiller & AHU Bank", "hvac", 320.0, "1,200 TR", "Basement & Roof Plant"),
    ("LED Office & Core Lighting", "lighting", 110.0, "25,000 m²", "Floors 1-20"),
    ("High-Speed Passenger Elevators (8x)", "elevator", 145.0, "8 Cars @ 1,600 kg", "Core Shafts A-B"),
    ("Hydro-Pneumatic Booster & Chilled Pumps", "pump", 65.0, "450 LPM", "Basement Pump Room"),
    ("Fresh Air & Exhaust Ventilation Fans", "ventilation", 75.0, "95,000 CFM", "Mechanical Floors"),
    ("UPS, IT Closets & Plug Loads", "other", 120.0, "200 kVA", "All Tenant Floors"),
]


def ensure_default_demo_building(db: Session) -> Building:
    """Create the default hypothetical demonstration building + equipment if DB is empty."""
    bldg = db.query(Building).order_by(Building.id.asc()).first()
    if bldg:
        return bldg

    bldg = Building(
        name="SmartTower Commercial Complex",
        location="Hyderabad, India",
        floors=20,
        total_area_sqm=25000.0,
        max_occupancy=1500,
        avg_occupancy=950,
        operating_start_hour=8,
        operating_end_hour=20,
        electricity_tariff_inr=8.0,
        water_tariff_inr=0.08,
        weight_electricity=0.50,
        weight_water=0.25,
        weight_equipment=0.25,
        anomaly_deviation_threshold_pct=20.0,
        is_demo_assumed=True,
    )
    db.add(bldg)
    db.flush()

    for name, cat, kw, cap, zone in DEFAULT_EQUIPMENT:
        db.add(
            Equipment(
                building_id=bldg.id,
                name=name,
                category=cat,
                rated_power_kw=kw,
                rated_capacity=cap,
                zone_or_floors=zone,
                installed_year=2022,
                status="operational",
            )
        )
    db.commit()
    db.refresh(bldg)
    return bldg


def store_dataset_dataframe(
    db: Session,
    building: Building,
    df: "pd.DataFrame",
    name: str,
    source: str,
    is_synthetic: bool,
    random_seed: Optional[int],
    quality_score: float,
    quality_report: Dict[str, Any],
    file_path: Optional[str] = None,
) -> Dataset:
    """Persist validated Dataset metadata and ConsumptionRecord rows."""
    import pandas as pd

    ts_series = pd.to_datetime(df["timestamp"])
    ds = Dataset(
        building_id=building.id,
        name=name,
        source=source,
        is_synthetic=is_synthetic,
        random_seed=random_seed,
        row_count=len(df),
        validation_status="valid",
        quality_score=quality_score,
        quality_report=quality_report,
        file_path=file_path,
        start_timestamp=ts_series.min().to_pydatetime(),
        end_timestamp=ts_series.max().to_pydatetime(),
    )
    db.add(ds)
    db.flush()

    records = [
        {
            "building_id": building.id,
            "dataset_id": ds.id,
            "timestamp": pd.to_datetime(row["timestamp"]).to_pydatetime(),
            "occupancy": int(row["occupancy"]),
            "outdoor_temperature_c": float(row["outdoor_temperature_c"]),
            "indoor_temperature_c": float(row["indoor_temperature_c"]),
            "humidity_percent": float(row["humidity_percent"]),
            "electricity_kwh": float(row["electricity_kwh"]),
            "water_litres": float(row["water_litres"]),
            "hvac_kwh": float(row["hvac_kwh"]),
            "lighting_kwh": float(row["lighting_kwh"]),
            "elevator_kwh": float(row["elevator_kwh"]),
            "pump_kwh": float(row["pump_kwh"]),
            "ventilation_kwh": float(row["ventilation_kwh"]),
            "other_equipment_kwh": float(row["other_equipment_kwh"]),
            "equipment_operating_hours": float(row["equipment_operating_hours"]),
            "is_anomaly_gt": bool(row.get("is_anomaly_gt", False)),
            "anomaly_type_gt": str(row.get("anomaly_type_gt", "") or ""),
        }
        for row in df.to_dict(orient="records")
    ]
    db.bulk_insert_mappings(ConsumptionRecord, records)
    db.commit()
    db.refresh(ds)
    return ds


def ensure_building_has_demo_data(db: Session, building_id: int) -> None:
    """Lazily seed synthetic dataset and ML run if building is demo-assumed and has no data yet."""
    has_ds = db.query(Dataset.id).filter(Dataset.building_id == building_id).first()
    if has_ds:
        return
    bldg = db.query(Building).filter(Building.id == building_id).first()
    if bldg and bldg.is_demo_assumed:
        seed_demo_workspace_if_needed(db)


def load_dataset_dataframe(
    db: Session,
    building_id: int,
    dataset_id: Optional[int] = None,
) -> Tuple[Dataset, "pd.DataFrame"]:
    """Load latest (or specified) dataset and its consumption records into a DataFrame."""
    import pandas as pd
    q = db.query(Dataset).filter(Dataset.building_id == building_id)
    if dataset_id is not None:
        ds = q.filter(Dataset.id == dataset_id).first()
    else:
        ds = q.order_by(Dataset.uploaded_at.desc(), Dataset.id.desc()).first()
    if not ds:
        bldg = db.query(Building).filter(Building.id == building_id).first()
        if bldg and bldg.is_demo_assumed:
            seed_demo_workspace_if_needed(db)
            ds = db.query(Dataset).filter(Dataset.building_id == building_id).order_by(Dataset.id.desc()).first()
    if not ds:
        raise ValueError("No dataset available for this building. Generate a simulation dataset or upload a CSV first.")

    rows = (
        db.query(ConsumptionRecord)
        .filter(ConsumptionRecord.building_id == building_id, ConsumptionRecord.dataset_id == ds.id)
        .order_by(ConsumptionRecord.timestamp.asc())
        .all()
    )
    if not rows:
        raise ValueError("Dataset contains no consumption records.")

    df = pd.DataFrame(
        [
            {
                "timestamp": r.timestamp,
                "building_id": r.building_id,
                "occupancy": r.occupancy,
                "outdoor_temperature_c": r.outdoor_temperature_c,
                "indoor_temperature_c": r.indoor_temperature_c,
                "humidity_percent": r.humidity_percent,
                "electricity_kwh": r.electricity_kwh,
                "water_litres": r.water_litres,
                "hvac_kwh": r.hvac_kwh,
                "lighting_kwh": r.lighting_kwh,
                "elevator_kwh": r.elevator_kwh,
                "pump_kwh": r.pump_kwh,
                "ventilation_kwh": r.ventilation_kwh,
                "other_equipment_kwh": r.other_equipment_kwh,
                "equipment_operating_hours": r.equipment_operating_hours,
                "is_anomaly_gt": r.is_anomaly_gt,
                "anomaly_type_gt": r.anomaly_type_gt,
            }
            for r in rows
        ]
    )
    return ds, df


def run_full_ml_and_assessment(
    db: Session,
    building: Building,
    dataset_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Train ML models on dataset, persist predictions/anomalies, assess efficiency, and generate recommendations."""
    import pandas as pd
    from app.ml.train import train_building_models
    from app.services.efficiency_engine import assess_building_efficiency
    from app.services.recommendation_engine import generate_recommendations

    settings = get_settings()
    ds, df = load_dataset_dataframe(db, building.id, dataset_id)

    train_out = train_building_models(
        df=df,
        building_id=building.id,
        model_dir=settings.model_path,
        max_occupancy=building.max_occupancy,
        operating_start_hour=building.operating_start_hour,
        operating_end_hour=building.operating_end_hour,
        deviation_threshold_pct=building.anomaly_deviation_threshold_pct,
        random_state=ds.random_seed or 42,
    )

    model_run = ModelRun(
        building_id=building.id,
        dataset_id=ds.id,
        version=train_out["version"],
        status="completed",
        train_size=train_out["train_size"],
        val_size=train_out["val_size"],
        test_size=train_out["test_size"],
        feature_config=train_out["feature_config"],
        metrics=train_out["metrics"],
        feature_importance=train_out["feature_importance"],
        cluster_summary=train_out["cluster_summary"],
        artifact_path=train_out["artifact_path"],
        artifact_blob=train_out.get("artifact_blob"),
    )
    db.add(model_run)
    db.flush()

    # Clear prior predictions/anomalies for this dataset to keep analytical views crisp
    db.query(Prediction).filter(Prediction.building_id == building.id, Prediction.dataset_id == ds.id).delete()
    db.query(Anomaly).filter(Anomaly.building_id == building.id, Anomaly.dataset_id == ds.id).delete()

    pred_df: pd.DataFrame = train_out["predictions_df"]
    merged = df.merge(pred_df, on="timestamp", how="inner")

    pred_objs = [
        {
            "building_id": building.id,
            "dataset_id": ds.id,
            "model_run_id": model_run.id,
            "timestamp": pd.to_datetime(row["timestamp"]).to_pydatetime(),
            "actual_electricity_kwh": float(row["electricity_kwh"]),
            "expected_electricity_kwh": float(row["expected_electricity_kwh"]),
            "residual_electricity_kwh": round(float(row["electricity_kwh"] - row["expected_electricity_kwh"]), 2),
            "actual_water_litres": float(row["water_litres"]),
            "expected_water_litres": float(row["expected_water_litres"]),
            "residual_water_litres": round(float(row["water_litres"] - row["expected_water_litres"]), 2),
            "expected_hvac_kwh": float(row["expected_hvac_kwh"]),
            "expected_lighting_kwh": float(row["expected_lighting_kwh"]),
            "expected_elevator_kwh": float(row["expected_elevator_kwh"]),
            "expected_pump_kwh": float(row["expected_pump_kwh"]),
            "expected_ventilation_kwh": float(row["expected_ventilation_kwh"]),
            "expected_other_kwh": float(row["expected_other_kwh"]),
            "cluster_id": int(row["cluster_id"]),
            "cluster_label": str(row["cluster_label"]),
        }
        for row in merged.to_dict(orient="records")
    ]
    db.bulk_insert_mappings(Prediction, pred_objs)

    anom_objs = [
        {
            "building_id": building.id,
            "dataset_id": ds.id,
            "model_run_id": model_run.id,
            "timestamp": a["timestamp"],
            "anomaly_type": a["anomaly_type"],
            "affected_equipment": a["affected_equipment"],
            "severity": a["severity"],
            "anomaly_score": a["anomaly_score"],
            "actual_value": a["actual_value"],
            "expected_value": a["expected_value"],
            "excess_value": a["excess_value"],
            "deviation_pct": a["deviation_pct"],
            "unit": a["unit"],
            "possible_causes": a["possible_causes"],
            "suggested_investigation": a["suggested_investigation"],
            "status": "open",
        }
        for a in train_out["anomalies"]
    ]
    if anom_objs:
        db.bulk_insert_mappings(Anomaly, anom_objs)

    # Assess Efficiency & Recommendations for full period
    eff_dict = assess_building_efficiency(
        merged_df=merged,
        total_area_sqm=building.total_area_sqm,
        electricity_tariff_inr=building.electricity_tariff_inr,
        water_tariff_inr=building.water_tariff_inr,
        weight_electricity=building.weight_electricity,
        weight_water=building.weight_water,
        weight_equipment=building.weight_equipment,
    )
    assessment = EfficiencyAssessment(
        building_id=building.id,
        dataset_id=ds.id,
        model_run_id=model_run.id,
        **eff_dict,
    )
    db.add(assessment)
    db.flush()

    recs = generate_recommendations(
        merged_df=merged,
        anomalies=train_out["anomalies"],
        electricity_tariff_inr=building.electricity_tariff_inr,
        water_tariff_inr=building.water_tariff_inr,
        operating_start_hour=building.operating_start_hour,
        operating_end_hour=building.operating_end_hour,
        max_occupancy=building.max_occupancy,
    )
    db.query(Recommendation).filter(Recommendation.building_id == building.id).delete()
    rec_objs = [
        Recommendation(
            building_id=building.id,
            assessment_id=assessment.id,
            **r,
        )
        for r in recs
    ]
    db.bulk_save_objects(rec_objs)
    db.commit()

    return {
        "model_run_id": model_run.id,
        "version": model_run.version,
        "dataset_id": ds.id,
        "assessment_id": assessment.id,
        "overall_score": assessment.overall_score,
        "anomalies_detected": len(anom_objs),
        "recommendations_generated": len(rec_objs),
    }


def load_merged_predictions_df(
    db: Session,
    building_id: int,
    dataset_id: Optional[int] = None,
    period_start: Optional[datetime] = None,
    period_end: Optional[datetime] = None,
) -> Tuple[Dataset, Optional[ModelRun], "pd.DataFrame"]:
    """Load joined actual consumption + ML predictions filtered by date range."""
    import pandas as pd
    ds, raw_df = load_dataset_dataframe(db, building_id, dataset_id)
    run = (
        db.query(ModelRun)
        .filter(ModelRun.building_id == building_id, ModelRun.dataset_id == ds.id)
        .order_by(ModelRun.trained_at.desc(), ModelRun.id.desc())
        .first()
    )
    if not run:
        return ds, None, raw_df

    preds = (
        db.query(Prediction)
        .filter(
            Prediction.building_id == building_id,
            Prediction.dataset_id == ds.id,
            Prediction.model_run_id == run.id,
        )
        .order_by(Prediction.timestamp.asc())
        .all()
    )
    pred_df = pd.DataFrame(
        [
            {
                "timestamp": p.timestamp,
                "expected_electricity_kwh": p.expected_electricity_kwh,
                "residual_electricity_kwh": p.residual_electricity_kwh,
                "expected_water_litres": p.expected_water_litres,
                "residual_water_litres": p.residual_water_litres,
                "expected_hvac_kwh": p.expected_hvac_kwh,
                "expected_lighting_kwh": p.expected_lighting_kwh,
                "expected_elevator_kwh": p.expected_elevator_kwh,
                "expected_pump_kwh": p.expected_pump_kwh,
                "expected_ventilation_kwh": p.expected_ventilation_kwh,
                "expected_other_kwh": p.expected_other_kwh,
                "cluster_id": p.cluster_id,
                "cluster_label": p.cluster_label,
            }
            for p in preds
        ]
    )
    merged = raw_df.merge(pred_df, on="timestamp", how="inner") if not pred_df.empty else raw_df
    if period_start is not None:
        merged = merged[pd.to_datetime(merged["timestamp"]) >= pd.to_datetime(period_start)]
    if period_end is not None:
        merged = merged[pd.to_datetime(merged["timestamp"]) <= pd.to_datetime(period_end)]
    return ds, run, merged.reset_index(drop=True)


def seed_demo_workspace_if_needed(db: Session) -> None:
    """Populate initial demo building, 90-day synthetic dataset, and trained ML run on fresh start."""
    from app.services.synthetic_data import generate_synthetic_tower_dataset

    settings = get_settings()
    bldg = ensure_default_demo_building(db)
    existing_ds = db.query(Dataset).filter(Dataset.building_id == bldg.id).first()
    if not existing_ds:
        df, summary = generate_synthetic_tower_dataset(
            building_id=bldg.id,
            days=90,
            seed=42,
            max_occupancy=bldg.max_occupancy,
            operating_start_hour=bldg.operating_start_hour,
            operating_end_hour=bldg.operating_end_hour,
        )
        sample_csv_path = settings.data_path / "sample" / "sample_building_dataset.csv"
        try:
            df.to_csv(sample_csv_path, index=False)
        except OSError:
            pass
        store_dataset_dataframe(
            db=db,
            building=bldg,
            df=df,
            name="SmartTower 90-Day Synthetic Benchmark (Seed 42)",
            source="synthetic",
            is_synthetic=True,
            random_seed=42,
            quality_score=100.0,
            quality_report={"summary": summary, "warnings": []},
            file_path=str(sample_csv_path),
        )
    existing_run = db.query(ModelRun).filter(ModelRun.building_id == bldg.id).first()
    if not existing_run:
        run_full_ml_and_assessment(db, bldg)
