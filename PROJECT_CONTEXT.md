# PROJECT_CONTEXT.md — SmartTower AI

## Single Source of Truth & Architectural Decisions
- **Project**: SmartTower AI — ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower (Yantrayuv Assignment).
- **Environment**: Windows 11, Python 3.13.7 (`backend/.venv`), Node.js v24.19.0, npm 11.17.0, Git 2.51.0.
- **Demo Building Defaults (Explicitly Labelled Hypothetical Demonstration Assumptions)**:
  - Name: `SmartTower Commercial Complex`
  - Location: `Hyderabad, India`
  - Floors: `20`
  - Total Floor Area: `25,000 m²`
  - Max Occupancy: `1,500`
  - Operating Hours: `08:00` to `20:00`
  - Electricity Tariff: `₹8.00 / kWh`
  - Water Tariff: `₹0.08 / L`
  - Dataset: 90 days hourly (`2,160` records), `random_seed=42`, with separate `is_anomaly_gt` and `anomaly_type_gt` columns in ground-truth metadata (kept strictly separated from inference features; never leaked into predictions).

## Key Engineering Rules & Constraints
1. **No Double Counting**: `electricity_kwh` MUST equal `hvac_kwh + lighting_kwh + elevator_kwh + pump_kwh + ventilation_kwh + other_equipment_kwh` (within floating-point rounding tolerance). Equipment-level efficiency is a diagnostic dimension (25% weight) and equipment savings are reconciled against total electricity excess so financial savings are never double-counted.
2. **No Data Leakage**: Prediction models only use exogenous / temporal / lagged-historical inputs (`hour`, `day_of_week`, `is_weekend`, `is_working_hours`, `occupancy`, `occupancy_rate`, `outdoor_temperature_c`, `indoor_temperature_c`, `humidity_percent`, `temp_diff_c`, `equipment_operating_hours`, and strictly past lag/rolling features where causal). Target consumption and same-timestamp subsystem values are NEVER used to predict total electricity/water.
3. **Train on Normal Periods**: Chronological train/validation/test split (70% / 15% / 15%). Training fits on verified/simulated normal operating rows in the train slice so injected inefficiencies do not become the "normal" baseline.
4. **Honesty & Transparency**: Never fabricate metrics, accuracy, savings, or deployment URLs. Display only actual computed evaluation metrics (MAE, RMSE, R², Precision, Recall, F1). Mark synthetic data clearly in UI and reports. Label efficiency score as a proposed baseline-relative operational efficiency indicator, not an official building certification.
5. **Security**: Pydantic validation, SQLAlchemy ORM (parameterised), safe CSV upload validation (size cap, header & row checks, UUID-prefixed safe filenames, path-traversal protection), restricted CORS, no hardcoded secrets, rate limiting on expensive training/generation endpoints.

## Database Schema (Normalised Relational)
Tables: `buildings`, `equipment`, `datasets`, `consumption_records`, `model_runs`, `predictions`, `anomalies`, `efficiency_assessments`, `recommendations`, `reports`, `users`.
SQLite (`data/smarttower.db`) for local development; PostgreSQL-compatible types and SQLAlchemy 2.0 models.

## Design System
- Primary Navy: `#0F172A`, Primary Blue: `#2563EB`, Sustainability Green: `#10B981`, Cyan Accent: `#06B6D4`
- Background: `#F8FAFC`, White: `#FFFFFF`, Secondary Text: `#64748B`, Warning: `#F59E0B`, Critical: `#EF4444`
- Typography: `Inter` / `Manrope`
- Light & Dark mode toggle, clean crisp SaaS layout inspired by modern smart building OS interfaces.
