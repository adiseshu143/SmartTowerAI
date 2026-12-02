"""Datasets, CSV Upload/Template, Manual Entry, and Consumption Query endpoints."""
from datetime import datetime
import io
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import rate_limit_heavy_operation, resolve_safe_path, sanitize_filename
from app.database.session import get_db
from app.models.entities import Building, ConsumptionRecord, Dataset
from app.schemas.schemas import DatasetOut, ManualRecordCreate, SyntheticGenerateRequest


router = APIRouter(tags=["Datasets & Consumption"])


@router.get("/datasets", response_model=List[DatasetOut])
def list_datasets(building_id: Optional[int] = None, db: Session = Depends(get_db)):
    from app.services.pipeline_service import ensure_building_has_demo_data

    q = db.query(Dataset)
    if building_id is not None:
        ensure_building_has_demo_data(db, building_id)
        q = q.filter(Dataset.building_id == building_id)
    return q.order_by(Dataset.uploaded_at.desc(), Dataset.id.desc()).all()


@router.get("/datasets/template")
def download_csv_template():
    """Return a clean sample CSV template matching the expected ingestion schema."""
    from app.services.synthetic_data import REQUIRED_COLUMNS, generate_synthetic_tower_dataset

    sample_df, _ = generate_synthetic_tower_dataset(building_id=1, days=2, seed=42)
    sample_df = sample_df[REQUIRED_COLUMNS].head(24)
    buf = io.StringIO()
    sample_df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=smarttower_template.csv"},
    )


@router.post("/datasets/generate", dependencies=[Depends(rate_limit_heavy_operation)])
def generate_synthetic_dataset(payload: SyntheticGenerateRequest, db: Session = Depends(get_db)):
    from app.services.pipeline_service import run_full_ml_and_assessment, store_dataset_dataframe
    from app.services.synthetic_data import generate_synthetic_tower_dataset

    settings = get_settings()
    if payload.building_id is not None:
        bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    else:
        bldg = db.query(Building).order_by(Building.id.asc()).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")

    df, summary = generate_synthetic_tower_dataset(
        building_id=bldg.id,
        days=payload.days,
        seed=payload.seed,
        max_occupancy=bldg.max_occupancy,
        operating_start_hour=bldg.operating_start_hour,
        operating_end_hour=bldg.operating_end_hour,
    )
    safe_name = sanitize_filename(f"synthetic_seed{payload.seed}_{payload.days}d.csv", ".csv")
    dest_path = resolve_safe_path(settings.data_path / "sample", safe_name)
    try:
        df.to_csv(dest_path, index=False)
    except OSError:
        pass

    ds = store_dataset_dataframe(
        db=db,
        building=bldg,
        df=df,
        name=payload.name,
        source="synthetic",
        is_synthetic=True,
        random_seed=payload.seed,
        quality_score=100.0,
        quality_report={"summary": summary, "warnings": []},
        file_path=str(dest_path),
    )
    ml_summary = run_full_ml_and_assessment(db, bldg, ds.id)
    return {"dataset": DatasetOut.model_validate(ds), "summary": summary, "ml_pipeline": ml_summary}


@router.post("/datasets/upload", dependencies=[Depends(rate_limit_heavy_operation)])
async def upload_csv_dataset(
    building_id: int = Form(...),
    name: str = Form("Uploaded Building Dataset"),
    auto_train: bool = Form(True),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    import pandas as pd
    from app.ml.preprocessing import validate_and_preprocess_dataframe
    from app.services.pipeline_service import run_full_ml_and_assessment, store_dataset_dataframe

    settings = get_settings()
    bldg = db.query(Building).filter(Building.id == building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted.")

    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB limit.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    try:
        raw_df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Unable to parse CSV file: {exc}") from exc

    validation = validate_and_preprocess_dataframe(raw_df, building_id=bldg.id)
    if not validation.is_valid:
        raise HTTPException(
            status_code=422,
            detail={"message": "CSV validation failed.", "errors": validation.errors, "warnings": validation.warnings},
        )

    safe_name = sanitize_filename(file.filename, ".csv")
    raw_dest = resolve_safe_path(settings.data_path / "raw", safe_name)
    try:
        raw_dest.write_bytes(content)
    except OSError:
        pass

    ds = store_dataset_dataframe(
        db=db,
        building=bldg,
        df=validation.df,
        name=name.strip() or file.filename,
        source="csv_upload",
        is_synthetic=False,
        random_seed=None,
        quality_score=validation.quality_score,
        quality_report=validation.quality_report,
        file_path=str(raw_dest),
    )
    ml_summary = None
    if auto_train and len(validation.df) >= 48:
        ml_summary = run_full_ml_and_assessment(db, bldg, ds.id)

    return {
        "dataset": DatasetOut.model_validate(ds),
        "warnings": validation.warnings,
        "ml_pipeline": ml_summary,
    }


@router.get("/datasets/{dataset_id}/preview")
def preview_dataset(
    dataset_id: int,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    total = db.query(ConsumptionRecord).filter(ConsumptionRecord.dataset_id == dataset_id).count()
    rows = (
        db.query(ConsumptionRecord)
        .filter(ConsumptionRecord.dataset_id == dataset_id)
        .order_by(ConsumptionRecord.timestamp.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "dataset": DatasetOut.model_validate(ds),
        "total_rows": total,
        "offset": offset,
        "limit": limit,
        "rows": [
            {
                "timestamp": r.timestamp.isoformat(),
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
            }
            for r in rows
        ],
    }


@router.post("/consumption/manual", status_code=status.HTTP_201_CREATED)
def add_manual_record(payload: ManualRecordCreate, db: Session = Depends(get_db)):
    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")

    ds = (
        db.query(Dataset)
        .filter(Dataset.building_id == bldg.id)
        .order_by(Dataset.uploaded_at.desc(), Dataset.id.desc())
        .first()
    )
    if not ds:
        ds = Dataset(
            building_id=bldg.id,
            name="Manual Entry Log",
            source="manual",
            is_synthetic=False,
            row_count=0,
            validation_status="valid",
            quality_score=100.0,
        )
        db.add(ds)
        db.flush()

    total_elec = round(
        payload.hvac_kwh
        + payload.lighting_kwh
        + payload.elevator_kwh
        + payload.pump_kwh
        + payload.ventilation_kwh
        + payload.other_equipment_kwh,
        2,
    )
    ts_naive = payload.timestamp.replace(tzinfo=None)
    existing = (
        db.query(ConsumptionRecord)
        .filter(
            ConsumptionRecord.building_id == bldg.id,
            ConsumptionRecord.dataset_id == ds.id,
            ConsumptionRecord.timestamp == ts_naive,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="A record for this exact timestamp already exists in the active dataset.")

    rec = ConsumptionRecord(
        building_id=bldg.id,
        dataset_id=ds.id,
        timestamp=ts_naive,
        occupancy=payload.occupancy,
        outdoor_temperature_c=payload.outdoor_temperature_c,
        indoor_temperature_c=payload.indoor_temperature_c,
        humidity_percent=payload.humidity_percent,
        electricity_kwh=total_elec,
        water_litres=payload.water_litres,
        hvac_kwh=payload.hvac_kwh,
        lighting_kwh=payload.lighting_kwh,
        elevator_kwh=payload.elevator_kwh,
        pump_kwh=payload.pump_kwh,
        ventilation_kwh=payload.ventilation_kwh,
        other_equipment_kwh=payload.other_equipment_kwh,
        equipment_operating_hours=payload.equipment_operating_hours,
        is_anomaly_gt=False,
        anomaly_type_gt="",
    )
    db.add(rec)
    ds.row_count += 1
    if not ds.start_timestamp or ts_naive < ds.start_timestamp:
        ds.start_timestamp = ts_naive
    if not ds.end_timestamp or ts_naive > ds.end_timestamp:
        ds.end_timestamp = ts_naive
    db.commit()
    return {"message": "Manual consumption record saved.", "electricity_kwh": total_elec, "dataset_id": ds.id}


@router.get("/consumption")
def get_consumption_records(
    building_id: int,
    dataset_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = Query(200, ge=1, le=2500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    if dataset_id is None:
        ds = (
            db.query(Dataset)
            .filter(Dataset.building_id == building_id)
            .order_by(Dataset.uploaded_at.desc(), Dataset.id.desc())
            .first()
        )
        if not ds:
            return {"total": 0, "rows": []}
        dataset_id = ds.id

    q = db.query(ConsumptionRecord).filter(
        ConsumptionRecord.building_id == building_id,
        ConsumptionRecord.dataset_id == dataset_id,
    )
    if start_date:
        q = q.filter(ConsumptionRecord.timestamp >= start_date.replace(tzinfo=None))
    if end_date:
        q = q.filter(ConsumptionRecord.timestamp <= end_date.replace(tzinfo=None))

    total = q.count()
    rows = q.order_by(ConsumptionRecord.timestamp.asc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "dataset_id": dataset_id,
        "rows": [
            {
                "timestamp": r.timestamp.isoformat(),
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
            }
            for r in rows
        ],
    }
