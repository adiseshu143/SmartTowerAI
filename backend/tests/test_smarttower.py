"""Comprehensive backend, ML, efficiency, security, and API tests for SmartTower AI."""
import io
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.core.config import resolve_database_url_and_source
from app.core.security import resolve_safe_path, sanitize_csv_cell
from app.database.session import check_db_health, normalize_database_url
from app.main import app
from app.ml.feature_engineering import PREDICTION_FEATURES
from app.ml.preprocessing import SUBSYSTEM_COLS, validate_and_preprocess_dataframe
from app.ml.train import train_building_models
from app.services.efficiency_engine import assess_building_efficiency, compute_resource_efficiency_score
from app.services.recommendation_engine import compute_savings_scenarios, generate_recommendations
from app.services.synthetic_data import generate_synthetic_tower_dataset


def test_synthetic_data_reproducible_and_reconciled():
    df1, sum1 = generate_synthetic_tower_dataset(days=90, seed=42)
    df2, _ = generate_synthetic_tower_dataset(days=90, seed=42)
    assert len(df1) == 2160
    assert sum1["is_synthetic"] is True
    assert sum1["total_injected_anomalies"] > 20
    pd.testing.assert_frame_equal(df1, df2)
    sub_sum = df1[SUBSYSTEM_COLS].sum(axis=1).round(2)
    assert (df1["electricity_kwh"] - sub_sum).abs().max() <= 0.05


def test_preprocessing_validation_cases():
    # Empty dataset
    res_empty = validate_and_preprocess_dataframe(pd.DataFrame(), building_id=1)
    assert not res_empty.is_valid

    # Missing required columns
    res_cols = validate_and_preprocess_dataframe(pd.DataFrame({"timestamp": ["2026-10-01 00:00:00"]}), building_id=1)
    assert not res_cols.is_valid

    # Negative consumption
    df, _ = generate_synthetic_tower_dataset(days=2, seed=42)
    df_neg = df.copy()
    df_neg.loc[0, "hvac_kwh"] = -15.0
    res_neg = validate_and_preprocess_dataframe(df_neg, building_id=1)
    assert not res_neg.is_valid

    # Invalid timestamps + duplicates + missing values recovery
    df_dirty = df.copy()
    df_dirty.loc[1, "timestamp"] = "not-a-timestamp"
    df_dirty.loc[2, "occupancy"] = None
    df_dirty = pd.concat([df_dirty, df_dirty.iloc[[5]]], ignore_index=True)
    res_clean = validate_and_preprocess_dataframe(df_dirty, building_id=1)
    assert res_clean.is_valid
    assert len(res_clean.df) == len(df) - 1
    assert res_clean.quality_score < 100.0


def test_ml_pipeline_no_leakage_and_metrics(tmp_path: Path):
    for forbidden in ("electricity_kwh", "water_litres", "hvac_kwh", "is_anomaly_gt"):
        assert forbidden not in PREDICTION_FEATURES

    df, _ = generate_synthetic_tower_dataset(days=90, seed=42)
    out = train_building_models(df=df, building_id=99, model_dir=tmp_path)
    assert out["train_size"] + out["val_size"] + out["test_size"] == 2160
    assert Path(out["artifact_path"]).exists()

    elec_r2 = out["metrics"]["electricity"]["random_forest_test_normal"]["r2"]
    assert elec_r2 > 0.75
    anom_eval = out["metrics"]["anomaly_detection"]["overall"]
    assert anom_eval["precision"] > 0.5
    assert anom_eval["recall"] > 0.5
    assert anom_eval["f1"] > 0.5
    assert len(out["cluster_summary"]) >= 2


def test_efficiency_engine_edge_cases():
    # Zero consumption when expected > 0 must NOT award 100%
    zero_guard = compute_resource_efficiency_score(actual=0.0, expected=120.0)
    assert zero_guard["score"] == 0.0
    assert zero_guard["status"] == "verify_meter_or_outage"

    # Normal <= expected capped at 100
    good = compute_resource_efficiency_score(actual=90.0, expected=100.0)
    assert good["score"] == 100.0

    # Invalid weights raise ValueError
    df, _ = generate_synthetic_tower_dataset(days=2, seed=42)
    df["expected_electricity_kwh"] = df["electricity_kwh"]
    df["expected_water_litres"] = df["water_litres"]
    for col, exp in [
        ("hvac_kwh", "expected_hvac_kwh"),
        ("lighting_kwh", "expected_lighting_kwh"),
        ("elevator_kwh", "expected_elevator_kwh"),
        ("pump_kwh", "expected_pump_kwh"),
        ("ventilation_kwh", "expected_ventilation_kwh"),
        ("other_equipment_kwh", "expected_other_kwh"),
    ]:
        df[exp] = df[col]

    with pytest.raises(ValueError):
        assess_building_efficiency(df, 25000.0, 8.0, 0.08, 0.5, 0.5, 0.5)


def test_recommendation_engine_and_no_double_counting():
    df, _ = generate_synthetic_tower_dataset(days=90, seed=42)
    df["expected_electricity_kwh"] = df["electricity_kwh"] * 0.90
    df["expected_water_litres"] = df["water_litres"] * 0.88
    df["expected_hvac_kwh"] = df["hvac_kwh"] * 0.82
    df["expected_lighting_kwh"] = df["lighting_kwh"] * 0.85
    df["expected_elevator_kwh"] = df["elevator_kwh"] * 0.85
    df["expected_pump_kwh"] = df["pump_kwh"] * 0.85
    df["expected_ventilation_kwh"] = df["ventilation_kwh"] * 0.85
    df["expected_other_kwh"] = df["other_equipment_kwh"] * 0.95

    recs = generate_recommendations(df, [], electricity_tariff_inr=8.0, water_tariff_inr=0.08, recoverable_fraction=0.65)
    assert len(recs) >= 3
    total_elec_excess = (df["electricity_kwh"] - df["expected_electricity_kwh"]).clip(lower=0.0).sum()
    sum_rec_elec = sum(r["estimated_electricity_savings_kwh"] for r in recs)
    assert sum_rec_elec <= total_elec_excess * 0.65 + 1.0

    scenarios = compute_savings_scenarios(1000.0, 5000.0, 8.0, 0.08)
    assert scenarios["scenarios"]["low"]["total_savings_inr"] < scenarios["scenarios"]["high"]["total_savings_inr"]


def test_security_helpers(tmp_path: Path):
    safe = resolve_safe_path(tmp_path, "../../etc/passwd")
    assert safe.parent == tmp_path.resolve()
    assert sanitize_csv_cell("=CMD()") == "'=CMD()"


def test_neon_database_resolution_and_ssl_normalization(monkeypatch):
    # Production must prioritise NEON_DATABASE_URL over DATABASE_URL
    monkeypatch.setenv("NEON_DATABASE_URL", "postgres://u:p@ep-abc.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require")
    monkeypatch.setenv("DATABASE_URL", "postgresql://other:pass@localhost/other")
    url, src = resolve_database_url_and_source(is_vercel=True, environment="production")
    assert src == "NEON_DATABASE_URL"
    norm = normalize_database_url(url)
    assert norm.startswith("postgresql+psycopg2://")
    assert "sslmode=require" in norm
    assert "channel_binding" not in norm

    # Production must NEVER silently fall back to SQLite when all Postgres vars are absent
    for k in ("NEON_DATABASE_URL", "NEON_POSTGRES_URL", "POSTGRES_URL", "DATABASE_URL"):
        monkeypatch.delenv(k, raising=False)
    prod_url, prod_src = resolve_database_url_and_source(is_vercel=True, environment="production")
    assert prod_url is None
    assert prod_src == "missing_production_database_url"

    # Local dev preserves SQLite fallback
    dev_url, dev_src = resolve_database_url_and_source(is_vercel=False, environment="development")
    assert dev_src == "local_sqlite"
    assert dev_url.startswith("sqlite:///")

    health = check_db_health()
    assert health["connected"] is True


def test_api_end_to_end_workflow():
    with TestClient(app) as client:
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"
        assert r.json()["database"]["connected"] is True

        bldgs = client.get("/api/buildings").json()
        assert len(bldgs) >= 1
        bid = bldgs[0]["id"]

        put_b = client.put(f"/api/buildings/{bid}", json={"electricity_tariff_inr": bldgs[0]["electricity_tariff_inr"]})
        assert put_b.status_code == 200

        ds_list = client.get(f"/api/datasets?building_id={bid}")
        assert ds_list.status_code == 200
        assert len(ds_list.json()) >= 1

        ov = client.get(f"/api/analytics/overview?building_id={bid}")
        assert ov.status_code == 200
        ov_data = ov.json()
        assert ov_data["dataset"]["is_synthetic"] is True
        assert ov_data["efficiency"]["overall_score"] > 0

        elec = client.get(f"/api/analytics/electricity?building_id={bid}&granularity=daily")
        assert elec.status_code == 200

        water = client.get(f"/api/analytics/water?building_id={bid}")
        assert water.status_code == 200

        equip = client.get(f"/api/analytics/equipment?building_id={bid}")
        assert equip.status_code == 200
        assert len(equip.json()["equipment"]) == 6

        metrics = client.get(f"/api/ml/metrics?building_id={bid}")
        assert metrics.status_code == 200
        assert "electricity" in metrics.json()["metrics"]

        anoms = client.get(f"/api/anomalies?building_id={bid}").json()
        assert anoms["counts"]["total"] > 0
        aid = anoms["anomalies"][0]["id"]
        patch_a = client.patch(f"/api/anomalies/{aid}/status", json={"status": "acknowledged"})
        assert patch_a.status_code == 200

        recs = client.get(f"/api/recommendations?building_id={bid}").json()
        assert len(recs["recommendations"]) > 0
        rid = recs["recommendations"][0]["id"]
        patch_r = client.patch(f"/api/recommendations/{rid}/status", json={"status": "under_review"})
        assert patch_r.status_code == 200

        eff_sum = client.get(f"/api/efficiency/summary?building_id={bid}")
        assert eff_sum.status_code == 200
        assert eff_sum.json()["overall_score"] > 0

        scen = client.post("/api/recommendations/scenarios", json={"building_id": bid, "scenario": "medium"})
        assert scen.status_code == 200
        assert "scenarios" in scen.json()

        csv_exp = client.get(f"/api/reports/export/csv?building_id={bid}")
        assert csv_exp.status_code == 200

        rep = client.post("/api/reports/generate", json={"building_id": bid})
        assert rep.status_code == 200
        rep_id = rep.json()["id"]
        dl = client.get(f"/api/reports/{rep_id}/download")
        assert dl.status_code == 200
        assert dl.headers["content-type"] == "application/pdf"
        assert dl.content[:4] == b"%PDF"

        pred_pt = client.post(
            "/api/ml/predict",
            json={
                "building_id": bid,
                "timestamp": "2026-12-01T10:00:00",
                "occupancy": 900,
                "outdoor_temperature_c": 31.0,
                "indoor_temperature_c": 23.5,
                "humidity_percent": 50.0,
                "equipment_operating_hours": 1.0,
            },
        )
        assert pred_pt.status_code == 200
        assert pred_pt.json()["predictions"]["expected_electricity_kwh"] > 0

        # Invalid CSV upload rejection
        bad_csv = io.BytesIO(b"col_a,col_b\n1,2\n")
        bad_up = client.post(
            "/api/datasets/upload",
            data={"building_id": str(bid), "name": "Bad CSV", "auto_train": "false"},
            files={"file": ("bad.csv", bad_csv, "text/csv")},
        )
        assert bad_up.status_code == 422
