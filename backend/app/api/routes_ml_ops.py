"""ML, Anomalies, Efficiency Assessment, Recommendations, and Reports endpoints."""
from datetime import datetime
import io
import json
import logging
from typing import Optional
import urllib.request

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, Response, StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import rate_limit_heavy_operation, resolve_safe_path, sanitize_csv_cell, sanitize_filename
from app.database.session import get_db
from app.models.entities import (
    Anomaly,
    Building,
    Dataset,
    EfficiencyAssessment,
    ModelRun,
    Recommendation,
    Report,
)
from app.schemas.schemas import (
    AssessEfficiencyRequest,
    GenerateReportRequest,
    PredictPointRequest,
    SavingsScenarioRequest,
    StatusUpdateRequest,
    TrainRequest,
)


router = APIRouter(tags=["ML, Anomalies, Efficiency & Reports"])


@router.post("/ml/train", dependencies=[Depends(rate_limit_heavy_operation)])
def train_models(payload: TrainRequest, db: Session = Depends(get_db)):
    from app.services.pipeline_service import run_full_ml_and_assessment

    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    try:
        res = run_full_ml_and_assessment(db, bldg, payload.dataset_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"status": "completed", **res}


@router.get("/ml/status")
def ml_status(building_id: int, db: Session = Depends(get_db)):
    from app.services.pipeline_service import ensure_building_has_demo_data

    ensure_building_has_demo_data(db, building_id)
    run = (
        db.query(ModelRun)
        .filter(ModelRun.building_id == building_id)
        .order_by(ModelRun.trained_at.desc(), ModelRun.id.desc())
        .first()
    )
    if not run:
        return {"trained": False, "status": "not_trained"}
    return {
        "trained": True,
        "model_run_id": run.id,
        "version": run.version,
        "status": run.status,
        "dataset_id": run.dataset_id,
        "train_size": run.train_size,
        "val_size": run.val_size,
        "test_size": run.test_size,
        "trained_at": run.trained_at.isoformat(),
    }


@router.get("/ml/metrics")
def ml_metrics(building_id: int, db: Session = Depends(get_db)):
    import pandas as pd
    from app.services.pipeline_service import ensure_building_has_demo_data, load_merged_predictions_df

    ensure_building_has_demo_data(db, building_id)
    run = (
        db.query(ModelRun)
        .filter(ModelRun.building_id == building_id)
        .order_by(ModelRun.trained_at.desc(), ModelRun.id.desc())
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="No trained model run found.")
    ds = db.query(Dataset).filter(Dataset.id == run.dataset_id).first()

    # Sample actual vs expected points for scatter/overlay verification on ML Insights page
    _ds, _run, df = load_merged_predictions_df(db, building_id, run.dataset_id)
    tail_df = df.tail(168) if len(df) > 168 else df
    actual_vs_pred = [
        {
            "timestamp": pd.to_datetime(r["timestamp"]).strftime("%m-%d %H:00"),
            "actual_electricity_kwh": round(float(r["electricity_kwh"]), 2),
            "expected_electricity_kwh": round(float(r["expected_electricity_kwh"]), 2),
            "actual_water_litres": round(float(r["water_litres"]), 2),
            "expected_water_litres": round(float(r["expected_water_litres"]), 2),
            "cluster_label": r.get("cluster_label", ""),
        }
        for r in tail_df.to_dict(orient="records")
    ]

    return {
        "model_run_id": run.id,
        "version": run.version,
        "status": run.status,
        "trained_at": run.trained_at.isoformat(),
        "is_synthetic": ds.is_synthetic if ds else True,
        "splits": {"train": run.train_size, "validation": run.val_size, "test": run.test_size},
        "feature_config": run.feature_config,
        "metrics": run.metrics,
        "feature_importance": run.feature_importance,
        "cluster_summary": run.cluster_summary,
        "actual_vs_predicted_sample": actual_vs_pred,
    }


@router.post("/ml/predict")
def ml_predict_point(payload: PredictPointRequest, db: Session = Depends(get_db)):
    from app.ml.prediction import load_latest_bundle, predict_single_point

    settings = get_settings()
    try:
        bundle = load_latest_bundle(settings.model_path, payload.building_id, db=db)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    preds = predict_single_point(
        bundle=bundle,
        timestamp=payload.timestamp.isoformat(),
        occupancy=payload.occupancy,
        outdoor_temperature_c=payload.outdoor_temperature_c,
        indoor_temperature_c=payload.indoor_temperature_c,
        humidity_percent=payload.humidity_percent,
        equipment_operating_hours=payload.equipment_operating_hours,
    )
    return {"model_version": bundle["version"], "predictions": preds}


@router.get("/anomalies")
def list_anomalies(
    building_id: int,
    severity: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    equipment: Optional[str] = None,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    from app.services.pipeline_service import ensure_building_has_demo_data

    ensure_building_has_demo_data(db, building_id)
    q = db.query(Anomaly).filter(Anomaly.building_id == building_id)
    if severity:
        q = q.filter(Anomaly.severity == severity)
    if status_filter:
        q = q.filter(Anomaly.status == status_filter)
    if equipment:
        q = q.filter(Anomaly.affected_equipment == equipment)

    all_rows = db.query(Anomaly).filter(Anomaly.building_id == building_id).all()
    counts = {
        "total": len(all_rows),
        "critical": sum(1 for a in all_rows if a.severity == "critical"),
        "high": sum(1 for a in all_rows if a.severity == "high"),
        "medium": sum(1 for a in all_rows if a.severity == "medium"),
        "low": sum(1 for a in all_rows if a.severity == "low"),
        "open": sum(1 for a in all_rows if a.status == "open"),
    }

    total_filtered = q.count()
    items = q.order_by(Anomaly.timestamp.desc()).offset(offset).limit(limit).all()
    return {
        "counts": counts,
        "total_filtered": total_filtered,
        "anomalies": [
            {
                "id": a.id,
                "timestamp": a.timestamp.isoformat(),
                "anomaly_type": a.anomaly_type,
                "affected_equipment": a.affected_equipment,
                "severity": a.severity,
                "anomaly_score": a.anomaly_score,
                "actual_value": a.actual_value,
                "expected_value": a.expected_value,
                "excess_value": a.excess_value,
                "deviation_pct": a.deviation_pct,
                "unit": a.unit,
                "possible_causes": a.possible_causes,
                "suggested_investigation": a.suggested_investigation,
                "status": a.status,
            }
            for a in items
        ],
    }


@router.patch("/anomalies/{anomaly_id}/status")
def update_anomaly_status(anomaly_id: int, payload: StatusUpdateRequest, db: Session = Depends(get_db)):
    allowed = {"open", "acknowledged", "resolved", "dismissed"}
    if payload.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(allowed)}.")
    anom = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if not anom:
        raise HTTPException(status_code=404, detail="Anomaly not found.")
    anom.status = payload.status
    db.commit()
    return {"id": anom.id, "status": anom.status}


@router.post("/efficiency/assess")
def assess_efficiency_endpoint(payload: AssessEfficiencyRequest, db: Session = Depends(get_db)):
    from app.services.efficiency_engine import assess_building_efficiency
    from app.services.pipeline_service import load_merged_predictions_df

    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    try:
        ds, run, df = load_merged_predictions_df(
            db,
            building_id=bldg.id,
            dataset_id=payload.dataset_id,
            period_start=payload.period_start.replace(tzinfo=None) if payload.period_start else None,
            period_end=payload.period_end.replace(tzinfo=None) if payload.period_end else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not run or "expected_electricity_kwh" not in df.columns:
        raise HTTPException(status_code=400, detail="Train ML models before assessing efficiency.")

    eff_dict = assess_building_efficiency(
        merged_df=df,
        total_area_sqm=bldg.total_area_sqm,
        electricity_tariff_inr=bldg.electricity_tariff_inr,
        water_tariff_inr=bldg.water_tariff_inr,
        weight_electricity=bldg.weight_electricity,
        weight_water=bldg.weight_water,
        weight_equipment=bldg.weight_equipment,
    )
    assessment = EfficiencyAssessment(
        building_id=bldg.id,
        dataset_id=ds.id,
        model_run_id=run.id,
        **eff_dict,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return {"assessment_id": assessment.id, **eff_dict}


@router.get("/efficiency/summary")
def get_efficiency_summary(building_id: int, db: Session = Depends(get_db)):
    from app.services.pipeline_service import ensure_building_has_demo_data

    ensure_building_has_demo_data(db, building_id)
    row = (
        db.query(EfficiencyAssessment)
        .filter(EfficiencyAssessment.building_id == building_id)
        .order_by(EfficiencyAssessment.assessed_at.desc(), EfficiencyAssessment.id.desc())
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="No efficiency assessment found.")
    return {
        "id": row.id,
        "building_id": row.building_id,
        "dataset_id": row.dataset_id,
        "period_start": row.period_start.isoformat(),
        "period_end": row.period_end.isoformat(),
        "electricity_score": row.electricity_score,
        "water_score": row.water_score,
        "equipment_score": row.equipment_score,
        "overall_score": row.overall_score,
        "total_actual_electricity_kwh": row.total_actual_electricity_kwh,
        "total_expected_electricity_kwh": row.total_expected_electricity_kwh,
        "excess_electricity_kwh": row.excess_electricity_kwh,
        "total_actual_water_litres": row.total_actual_water_litres,
        "total_expected_water_litres": row.total_expected_water_litres,
        "excess_water_litres": row.excess_water_litres,
        "eui_kwh_per_sqm": row.eui_kwh_per_sqm,
        "wui_litres_per_sqm": row.wui_litres_per_sqm,
        "potential_avoidable_cost_inr": row.potential_avoidable_cost_inr,
        "data_coverage_pct": row.data_coverage_pct,
        "confidence_level": row.confidence_level,
        "weights_used": row.weights_used,
        "equipment_scores": row.equipment_scores,
        "methodology_note": row.methodology_note,
    }


@router.get("/recommendations")
def list_recommendations(building_id: int, db: Session = Depends(get_db)):
    from app.services.pipeline_service import ensure_building_has_demo_data

    ensure_building_has_demo_data(db, building_id)
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.building_id == building_id)
        .order_by(Recommendation.estimated_financial_savings_inr.desc())
        .all()
    )
    return {
        "total_estimated_savings_inr": round(sum(r.estimated_financial_savings_inr for r in recs), 2),
        "recommendations": [
            {
                "id": r.id,
                "category": r.category,
                "affected_equipment": r.affected_equipment,
                "identified_problem": r.identified_problem,
                "supporting_evidence": r.supporting_evidence,
                "possible_root_cause": r.possible_root_cause,
                "recommended_action": r.recommended_action,
                "priority": r.priority,
                "estimated_electricity_savings_kwh": r.estimated_electricity_savings_kwh,
                "estimated_water_savings_litres": r.estimated_water_savings_litres,
                "estimated_financial_savings_inr": r.estimated_financial_savings_inr,
                "confidence": r.confidence,
                "difficulty": r.difficulty,
                "status": r.status,
            }
            for r in recs
        ],
    }


@router.patch("/recommendations/{rec_id}/status")
def update_recommendation_status(rec_id: int, payload: StatusUpdateRequest, db: Session = Depends(get_db)):
    allowed = {"open", "new", "under_review", "planned", "in_progress", "implemented", "dismissed"}
    if payload.status not in allowed:
        raise HTTPException(status_code=400, detail=f"Status must be one of {sorted(allowed)}.")
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec.status = payload.status
    db.commit()
    return {"id": rec.id, "status": rec.status}


@router.post("/recommendations/scenarios")
def calculate_scenarios(payload: SavingsScenarioRequest, db: Session = Depends(get_db)):
    from app.services.recommendation_engine import compute_savings_scenarios

    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    eff = (
        db.query(EfficiencyAssessment)
        .filter(EfficiencyAssessment.building_id == bldg.id)
        .order_by(EfficiencyAssessment.assessed_at.desc(), EfficiencyAssessment.id.desc())
        .first()
    )
    if not eff:
        raise HTTPException(status_code=404, detail="No efficiency assessment available.")
    elec_tariff = payload.electricity_tariff_inr if payload.electricity_tariff_inr is not None else bldg.electricity_tariff_inr
    water_tariff = payload.water_tariff_inr if payload.water_tariff_inr is not None else bldg.water_tariff_inr
    return compute_savings_scenarios(
        excess_electricity_kwh=eff.excess_electricity_kwh,
        excess_water_litres=eff.excess_water_litres,
        electricity_tariff_inr=elec_tariff,
        water_tariff_inr=water_tariff,
        custom_fraction=payload.custom_recoverable_fraction,
    )


def _upload_pdf_to_vercel_blob(filename: str, pdf_bytes: bytes, token: str) -> Optional[str]:
    """Upload PDF report bytes to Vercel Blob when BLOB_READ_WRITE_TOKEN is configured."""
    try:
        req = urllib.request.Request(
            url=f"https://blob.vercel-storage.com/{filename}",
            data=pdf_bytes,
            method="PUT",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/pdf",
                "x-add-random-suffix": "1",
            },
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return payload.get("url")
    except Exception as exc:
        logging.getLogger("smarttower.blob").warning("Vercel Blob upload skipped: %s", exc)
        return None


@router.post("/reports/generate")
def generate_report(payload: GenerateReportRequest, db: Session = Depends(get_db)):
    from app.reports.pdf_generator import generate_building_efficiency_pdf_bytes
    from app.services.efficiency_engine import assess_building_efficiency
    from app.services.pipeline_service import load_merged_predictions_df

    settings = get_settings()
    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")

    try:
        ds, run, df = load_merged_predictions_df(
            db,
            building_id=bldg.id,
            dataset_id=payload.dataset_id,
            period_start=payload.period_start.replace(tzinfo=None) if payload.period_start else None,
            period_end=payload.period_end.replace(tzinfo=None) if payload.period_end else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not run or "expected_electricity_kwh" not in df.columns:
        raise HTTPException(status_code=400, detail="Train ML models before generating a report.")

    eff_dict = assess_building_efficiency(
        merged_df=df,
        total_area_sqm=bldg.total_area_sqm,
        electricity_tariff_inr=bldg.electricity_tariff_inr,
        water_tariff_inr=bldg.water_tariff_inr,
        weight_electricity=bldg.weight_electricity,
        weight_water=bldg.weight_water,
        weight_equipment=bldg.weight_equipment,
    )
    assessment = EfficiencyAssessment(
        building_id=bldg.id,
        dataset_id=ds.id,
        model_run_id=run.id,
        **eff_dict,
    )
    db.add(assessment)
    db.flush()

    anomalies = (
        db.query(Anomaly)
        .filter(
            Anomaly.building_id == bldg.id,
            Anomaly.dataset_id == ds.id,
            Anomaly.timestamp >= eff_dict["period_start"],
            Anomaly.timestamp <= eff_dict["period_end"],
        )
        .all()
    )
    recs = (
        db.query(Recommendation)
        .filter(Recommendation.building_id == bldg.id)
        .order_by(Recommendation.estimated_financial_savings_inr.desc())
        .all()
    )

    safe_pdf_name = sanitize_filename(f"efficiency_report_{bldg.id}.pdf", ".pdf")
    pdf_bytes = generate_building_efficiency_pdf_bytes(
        building={
            "id": bldg.id,
            "name": bldg.name,
            "location": bldg.location,
            "floors": bldg.floors,
            "total_area_sqm": bldg.total_area_sqm,
            "electricity_tariff_inr": bldg.electricity_tariff_inr,
            "water_tariff_inr": bldg.water_tariff_inr,
        },
        dataset_meta={"id": ds.id, "is_synthetic": ds.is_synthetic, "random_seed": ds.random_seed},
        assessment=eff_dict,
        model_metrics=run.metrics or {},
        anomalies=[
            {
                "timestamp": a.timestamp,
                "affected_equipment": a.affected_equipment,
                "severity": a.severity,
                "actual_value": a.actual_value,
                "expected_value": a.expected_value,
                "deviation_pct": a.deviation_pct,
                "unit": a.unit,
            }
            for a in anomalies
        ],
        recommendations=[
            {
                "priority": r.priority,
                "affected_equipment": r.affected_equipment,
                "recommended_action": r.recommended_action,
                "estimated_electricity_savings_kwh": r.estimated_electricity_savings_kwh,
                "estimated_water_savings_litres": r.estimated_water_savings_litres,
                "estimated_financial_savings_inr": r.estimated_financial_savings_inr,
            }
            for r in recs
        ],
        merged_df=df,
    )

    try:
        pdf_path = resolve_safe_path(settings.reports_path, safe_pdf_name)
        pdf_path.write_bytes(pdf_bytes)
    except OSError:
        pass

    blob_url = None
    if settings.blob_read_write_token:
        blob_url = _upload_pdf_to_vercel_blob(safe_pdf_name, pdf_bytes, settings.blob_read_write_token)

    report = Report(
        building_id=bldg.id,
        assessment_id=assessment.id,
        title=payload.title or f"{bldg.name} Efficiency Report ({str(eff_dict['period_start'])[:10]} to {str(eff_dict['period_end'])[:10]})",
        report_type="efficiency_assessment",
        period_start=eff_dict["period_start"],
        period_end=eff_dict["period_end"],
        file_path=safe_pdf_name,
        pdf_blob=pdf_bytes,
        blob_url=blob_url,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "id": report.id,
        "title": report.title,
        "period_start": report.period_start.isoformat(),
        "period_end": report.period_end.isoformat(),
        "generated_at": report.generated_at.isoformat(),
        "overall_score": eff_dict["overall_score"],
        "blob_url": report.blob_url,
    }


@router.get("/reports")
def list_reports(building_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Report)
    if building_id is not None:
        q = q.filter(Report.building_id == building_id)
    rows = q.order_by(Report.generated_at.desc(), Report.id.desc()).all()
    return [
        {
            "id": r.id,
            "building_id": r.building_id,
            "title": r.title,
            "report_type": r.report_type,
            "period_start": r.period_start.isoformat(),
            "period_end": r.period_end.isoformat(),
            "generated_at": r.generated_at.isoformat(),
            "blob_url": r.blob_url,
        }
        for r in rows
    ]


@router.get("/reports/{report_id}/download")
def download_report(report_id: int, db: Session = Depends(get_db)):
    settings = get_settings()
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    if report.pdf_blob:
        return Response(
            content=report.pdf_blob,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="SmartTower_Efficiency_Report_{report.id}.pdf"'},
        )

    safe_path = resolve_safe_path(settings.reports_path, report.file_path)
    if safe_path.exists():
        return FileResponse(
            path=str(safe_path),
            media_type="application/pdf",
            filename=f"SmartTower_Efficiency_Report_{report.id}.pdf",
        )
    raise HTTPException(status_code=404, detail="Report PDF content is unavailable.")


@router.get("/reports/export/csv")
def export_analytical_csv(
    building_id: int,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    from app.services.pipeline_service import load_merged_predictions_df

    try:
        _ds, _run, df = load_merged_predictions_df(
            db,
            building_id=building_id,
            period_start=start_date.replace(tzinfo=None) if start_date else None,
            period_end=end_date.replace(tzinfo=None) if end_date else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    export_df = df.copy()
    for col in export_df.select_dtypes(include=["object"]).columns:
        export_df[col] = export_df[col].map(sanitize_csv_cell)

    buf = io.StringIO()
    export_df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=smarttower_analytics_bldg_{building_id}.csv"},
    )
