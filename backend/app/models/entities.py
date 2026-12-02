"""Normalised relational ORM models for SmartTower AI (11 tables)."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(40), default="facility_manager", nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Building(Base):
    __tablename__ = "buildings"
    __table_args__ = (
        CheckConstraint("floors > 0", name="ck_building_floors_pos"),
        CheckConstraint("total_area_sqm > 0", name="ck_building_area_pos"),
        CheckConstraint("max_occupancy > 0", name="ck_building_occ_pos"),
        CheckConstraint("electricity_tariff_inr >= 0", name="ck_building_elec_tariff"),
        CheckConstraint("water_tariff_inr >= 0", name="ck_building_water_tariff"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    location: Mapped[str] = mapped_column(String(160), nullable=False)
    floors: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    total_area_sqm: Mapped[float] = mapped_column(Float, default=25000.0, nullable=False)
    max_occupancy: Mapped[int] = mapped_column(Integer, default=1500, nullable=False)
    avg_occupancy: Mapped[int] = mapped_column(Integer, default=950, nullable=False)
    operating_start_hour: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    operating_end_hour: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    electricity_tariff_inr: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    water_tariff_inr: Mapped[float] = mapped_column(Float, default=0.08, nullable=False)
    weight_electricity: Mapped[float] = mapped_column(Float, default=0.50, nullable=False)
    weight_water: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    weight_equipment: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    anomaly_deviation_threshold_pct: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    is_demo_assumed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    equipment_items = relationship("Equipment", back_populates="building", cascade="all, delete-orphan")
    datasets = relationship("Dataset", back_populates="building", cascade="all, delete-orphan")


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # hvac, lighting, elevator, pump, ventilation, other
    rated_power_kw: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    rated_capacity: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    zone_or_floors: Mapped[str] = mapped_column(String(100), default="All Floors", nullable=False)
    installed_year: Mapped[int] = mapped_column(Integer, default=2021, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="operational", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    building = relationship("Building", back_populates="equipment_items")


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    source: Mapped[str] = mapped_column(String(40), nullable=False)  # synthetic, csv_upload, manual
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    random_seed: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(30), default="valid", nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    quality_report: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    file_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    start_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    end_timestamp: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    building = relationship("Building", back_populates="datasets")


class ConsumptionRecord(Base):
    __tablename__ = "consumption_records"
    __table_args__ = (
        UniqueConstraint("building_id", "dataset_id", "timestamp", name="uq_building_dataset_ts"),
        Index("ix_consumption_bldg_ts", "building_id", "timestamp"),
        Index("ix_consumption_dataset_ts", "dataset_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    occupancy: Mapped[int] = mapped_column(Integer, nullable=False)
    outdoor_temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    indoor_temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    humidity_percent: Mapped[float] = mapped_column(Float, nullable=False)

    electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    water_litres: Mapped[float] = mapped_column(Float, nullable=False)

    hvac_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    lighting_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    elevator_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    pump_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    ventilation_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    other_equipment_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    equipment_operating_hours: Mapped[float] = mapped_column(Float, nullable=False)

    # Ground-truth metadata ONLY for synthetic benchmark evaluation — NEVER fed to prediction models
    is_anomaly_gt: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    anomaly_type_gt: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)


class ModelRun(Base):
    __tablename__ = "model_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="completed", nullable=False)
    train_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    val_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    test_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    feature_config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    metrics: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    feature_importance: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    cluster_summary: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    artifact_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    artifact_blob: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    trained_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_pred_bldg_ts", "building_id", "timestamp"),
        Index("ix_pred_model_run", "model_run_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    model_run_id: Mapped[int] = mapped_column(ForeignKey("model_runs.id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    actual_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    residual_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)

    actual_water_litres: Mapped[float] = mapped_column(Float, nullable=False)
    expected_water_litres: Mapped[float] = mapped_column(Float, nullable=False)
    residual_water_litres: Mapped[float] = mapped_column(Float, nullable=False)

    expected_hvac_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_lighting_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_elevator_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_pump_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_ventilation_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    expected_other_kwh: Mapped[float] = mapped_column(Float, nullable=False)

    cluster_id: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cluster_label: Mapped[str] = mapped_column(String(64), default="Normal Office Hours", nullable=False)


class Anomaly(Base):
    __tablename__ = "anomalies"
    __table_args__ = (
        Index("ix_anom_bldg_ts", "building_id", "timestamp"),
        Index("ix_anom_severity_status", "severity", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    model_run_id: Mapped[int] = mapped_column(ForeignKey("model_runs.id", ondelete="CASCADE"), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    anomaly_type: Mapped[str] = mapped_column(String(80), nullable=False)
    affected_equipment: Mapped[str] = mapped_column(String(60), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # critical, high, medium, low
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    actual_value: Mapped[float] = mapped_column(Float, nullable=False)
    expected_value: Mapped[float] = mapped_column(Float, nullable=False)
    excess_value: Mapped[float] = mapped_column(Float, nullable=False)
    deviation_pct: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), default="kWh", nullable=False)
    possible_causes: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_investigation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)  # open, acknowledged, resolved, dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class EfficiencyAssessment(Base):
    __tablename__ = "efficiency_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False)
    model_run_id: Mapped[int] = mapped_column(ForeignKey("model_runs.id", ondelete="CASCADE"), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    electricity_score: Mapped[float] = mapped_column(Float, nullable=False)
    water_score: Mapped[float] = mapped_column(Float, nullable=False)
    equipment_score: Mapped[float] = mapped_column(Float, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)

    total_actual_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    total_expected_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    excess_electricity_kwh: Mapped[float] = mapped_column(Float, nullable=False)

    total_actual_water_litres: Mapped[float] = mapped_column(Float, nullable=False)
    total_expected_water_litres: Mapped[float] = mapped_column(Float, nullable=False)
    excess_water_litres: Mapped[float] = mapped_column(Float, nullable=False)

    eui_kwh_per_sqm: Mapped[float] = mapped_column(Float, nullable=False)
    wui_litres_per_sqm: Mapped[float] = mapped_column(Float, nullable=False)
    potential_avoidable_cost_inr: Mapped[float] = mapped_column(Float, nullable=False)
    data_coverage_pct: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(20), nullable=False)
    weights_used: Mapped[dict] = mapped_column(JSON, nullable=False)
    equipment_scores: Mapped[dict] = mapped_column(JSON, nullable=False)
    methodology_note: Mapped[str] = mapped_column(Text, nullable=False)
    assessed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("efficiency_assessments.id", ondelete="CASCADE"), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # energy, water, maintenance, scheduling
    affected_equipment: Mapped[str] = mapped_column(String(60), nullable=False)
    identified_problem: Mapped[str] = mapped_column(Text, nullable=False)
    supporting_evidence: Mapped[str] = mapped_column(Text, nullable=False)
    possible_root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False)  # critical, high, medium, low
    estimated_electricity_savings_kwh: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_water_savings_litres: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_financial_savings_inr: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="open", nullable=False)  # open, under_review, implemented, dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    building_id: Mapped[int] = mapped_column(ForeignKey("buildings.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("efficiency_assessments.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    report_type: Mapped[str] = mapped_column(String(40), default="efficiency_assessment", nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    pdf_blob: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    blob_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
