"""Idempotent Neon PostgreSQL schema initialization and sample dataset import script.

Reads NEON_DATABASE_URL_UNPOOLED (preferred for DDL/migrations), falling back to
NEON_DATABASE_URL -> NEON_POSTGRES_URL -> POSTGRES_URL -> DATABASE_URL.
Never deletes existing data or duplicates the sample dataset.
"""
import os
from pathlib import Path
import sys

import pandas as pd
from sqlalchemy.orm import Session, sessionmaker


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from app.database.session import build_engine, init_db  # noqa: E402
from app.models.entities import Dataset, ModelRun  # noqa: E402
from app.services.pipeline_service import (  # noqa: E402
    ensure_default_demo_building,
    run_full_ml_and_assessment,
    store_dataset_dataframe,
)
from app.services.synthetic_data import generate_synthetic_tower_dataset  # noqa: E402


def _load_dotenv_if_present() -> None:
    """Load .env or .env.local if present (e.g., after `vercel env pull .env.local`)."""
    for candidate in (ROOT / ".env.local", ROOT / ".env"):
        if not candidate.exists():
            continue
        for raw_line in candidate.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


def main() -> None:
    _load_dotenv_if_present()
    get_settings.cache_clear()
    settings = get_settings()

    target_url = settings.unpooled_database_url
    if not target_url or target_url.startswith("sqlite"):
        raise SystemExit(
            "ERROR: No Neon/PostgreSQL URL found. Pull Vercel env vars first "
            "(`vercel env pull .env.local`) or set NEON_DATABASE_URL / NEON_DATABASE_URL_UNPOOLED."
        )

    engine = build_engine(target_url, is_vercel=True)
    init_db(target_engine=engine)
    print("[1/3] Schema tables and additive column migrations verified on Neon PostgreSQL.")

    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False, class_=Session)
    db = SessionFactory()
    try:
        bldg = ensure_default_demo_building(db)
        existing_ds = db.query(Dataset).filter(Dataset.building_id == bldg.id).first()
        if not existing_ds:
            sample_csv = ROOT / "data" / "sample" / "sample_building_dataset.csv"
            if sample_csv.exists():
                df = pd.read_csv(sample_csv)
                summary = {
                    "row_count": len(df),
                    "days": max(1, len(df) // 24),
                    "seed": 42,
                    "is_synthetic": True,
                    "source_file": "data/sample/sample_building_dataset.csv",
                }
            else:
                df, summary = generate_synthetic_tower_dataset(
                    building_id=bldg.id,
                    days=90,
                    seed=42,
                    max_occupancy=bldg.max_occupancy,
                    operating_start_hour=bldg.operating_start_hour,
                    operating_end_hour=bldg.operating_end_hour,
                )

            store_dataset_dataframe(
                db=db,
                building=bldg,
                df=df,
                name="SmartTower 90-Day Simulation Dataset (Seed 42)",
                source="synthetic",
                is_synthetic=True,
                random_seed=42,
                quality_score=100.0,
                quality_report={"summary": summary, "warnings": []},
                file_path=str(sample_csv),
            )
            print(f"[2/3] Imported {len(df)} synthetic simulation records (is_synthetic=True).")
        else:
            print(f"[2/3] Existing dataset detected (id={existing_ds.id}); skipped duplicate import.")

        existing_run = db.query(ModelRun).filter(ModelRun.building_id == bldg.id).first()
        if not existing_run:
            ml_res = run_full_ml_and_assessment(db, bldg)
            print(
                f"[3/3] Initialized ML baseline {ml_res['version']} | "
                f"Overall Efficiency={ml_res['overall_score']}% | Anomalies={ml_res['anomalies_detected']}"
            )
        else:
            print(f"[3/3] Existing ML run detected (version={existing_run.version}); skipped retraining.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
