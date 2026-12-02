"""Pydantic v2 schemas for API request/response validation."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BuildingBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=160)
    location: str = Field(..., min_length=2, max_length=160)
    floors: int = Field(20, ge=1, le=200)
    total_area_sqm: float = Field(25000.0, gt=0)
    max_occupancy: int = Field(1500, ge=1)
    avg_occupancy: int = Field(950, ge=0)
    operating_start_hour: int = Field(8, ge=0, le=23)
    operating_end_hour: int = Field(20, ge=1, le=24)
    electricity_tariff_inr: float = Field(8.0, ge=0)
    water_tariff_inr: float = Field(0.08, ge=0)
    weight_electricity: float = Field(0.50, ge=0, le=1)
    weight_water: float = Field(0.25, ge=0, le=1)
    weight_equipment: float = Field(0.25, ge=0, le=1)
    anomaly_deviation_threshold_pct: float = Field(20.0, ge=5, le=200)
    is_demo_assumed: bool = True

    @model_validator(mode="after")
    def validate_weights_and_hours(self) -> "BuildingBase":
        total_w = round(self.weight_electricity + self.weight_water + self.weight_equipment, 4)
        if abs(total_w - 1.0) > 0.01:
            raise ValueError("Efficiency weights (electricity + water + equipment) must sum to 1.0 (100%).")
        if self.operating_end_hour <= self.operating_start_hour:
            raise ValueError("operating_end_hour must be greater than operating_start_hour.")
        if self.avg_occupancy > self.max_occupancy:
            raise ValueError("avg_occupancy cannot exceed max_occupancy.")
        return self


class BuildingCreate(BuildingBase):
    pass


class BuildingUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=160)
    location: Optional[str] = Field(None, min_length=2, max_length=160)
    floors: Optional[int] = Field(None, ge=1, le=200)
    total_area_sqm: Optional[float] = Field(None, gt=0)
    max_occupancy: Optional[int] = Field(None, ge=1)
    avg_occupancy: Optional[int] = Field(None, ge=0)
    operating_start_hour: Optional[int] = Field(None, ge=0, le=23)
    operating_end_hour: Optional[int] = Field(None, ge=1, le=24)
    electricity_tariff_inr: Optional[float] = Field(None, ge=0)
    water_tariff_inr: Optional[float] = Field(None, ge=0)
    weight_electricity: Optional[float] = Field(None, ge=0, le=1)
    weight_water: Optional[float] = Field(None, ge=0, le=1)
    weight_equipment: Optional[float] = Field(None, ge=0, le=1)
    anomaly_deviation_threshold_pct: Optional[float] = Field(None, ge=5, le=200)


class BuildingOut(BuildingBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class EquipmentCreate(BaseModel):
    building_id: int
    name: str = Field(..., min_length=2, max_length=140)
    category: str = Field(..., pattern="^(hvac|lighting|elevator|pump|ventilation|other)$")
    rated_power_kw: float = Field(..., gt=0)
    rated_capacity: Optional[str] = None
    zone_or_floors: str = "All Floors"
    installed_year: int = Field(2021, ge=1970, le=2030)
    status: str = Field("operational", pattern="^(operational|maintenance|attention)$")
    notes: Optional[str] = None


class EquipmentOut(EquipmentCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class SyntheticGenerateRequest(BaseModel):
    building_id: Optional[int] = None
    days: int = Field(90, ge=30, le=365)
    seed: int = Field(42, ge=0)
    name: str = "SmartTower 90-Day Synthetic Benchmark"


class ManualRecordCreate(BaseModel):
    building_id: int
    timestamp: datetime
    occupancy: int = Field(..., ge=0)
    outdoor_temperature_c: float = Field(..., ge=-20, le=60)
    indoor_temperature_c: float = Field(..., ge=10, le=45)
    humidity_percent: float = Field(..., ge=0, le=100)
    water_litres: float = Field(..., ge=0)
    hvac_kwh: float = Field(..., ge=0)
    lighting_kwh: float = Field(..., ge=0)
    elevator_kwh: float = Field(..., ge=0)
    pump_kwh: float = Field(..., ge=0)
    ventilation_kwh: float = Field(..., ge=0)
    other_equipment_kwh: float = Field(..., ge=0)
    equipment_operating_hours: float = Field(..., ge=0, le=24)


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    building_id: int
    name: str
    source: str
    is_synthetic: bool
    random_seed: Optional[int]
    row_count: int
    validation_status: str
    quality_score: float
    quality_report: Optional[Dict[str, Any]]
    start_timestamp: Optional[datetime]
    end_timestamp: Optional[datetime]
    uploaded_at: datetime


class TrainRequest(BaseModel):
    building_id: int
    dataset_id: Optional[int] = None


class PredictPointRequest(BaseModel):
    building_id: int
    timestamp: datetime
    occupancy: int = Field(..., ge=0)
    outdoor_temperature_c: float
    indoor_temperature_c: float
    humidity_percent: float = Field(..., ge=0, le=100)
    equipment_operating_hours: float = Field(..., ge=0, le=24)


class StatusUpdateRequest(BaseModel):
    status: str = Field(..., min_length=2, max_length=30)


class AssessEfficiencyRequest(BaseModel):
    building_id: int
    dataset_id: Optional[int] = None
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None


class GenerateReportRequest(BaseModel):
    building_id: int
    dataset_id: Optional[int] = None
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None
    title: Optional[str] = None


class SavingsScenarioRequest(BaseModel):
    building_id: int
    scenario: str = Field("medium", pattern="^(low|medium|high)$")
    custom_recoverable_fraction: Optional[float] = Field(None, ge=0.05, le=1.0)
    electricity_tariff_inr: Optional[float] = Field(None, ge=0)
    water_tariff_inr: Optional[float] = Field(None, ge=0)
