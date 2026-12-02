# SmartTower AI — Database Design

## Relational Schema (11 Normalised Tables)
Designed with SQLAlchemy 2.0 ORM supporting SQLite (local development) and PostgreSQL (production).

```mermaid
erDiagram
    buildings ||--o{ equipment : "has"
    buildings ||--o{ datasets : "ingests"
    buildings ||--o{ consumption_records : "logs"
    datasets ||--o{ consumption_records : "contains"
    datasets ||--o{ model_runs : "trains"
    model_runs ||--o{ predictions : "produces"
    model_runs ||--o{ anomalies : "flags"
    model_runs ||--o{ efficiency_assessments : "evaluates"
    efficiency_assessments ||--o{ recommendations : "drives"
    efficiency_assessments ||--o{ reports : "exports"
```

### Table Summary
1. `buildings`: Tower metadata, floor count, area (`total_area_sqm`), operating hours, tariffs (`₹/kWh`, `₹/L`), configurable weights, and `is_demo_assumed`.
2. `equipment`: Registered assets (`hvac`, `lighting`, `elevator`, `pump`, `ventilation`, `other`), rated power (kW), capacity, zone.
3. `datasets`: Source (`synthetic`, `csv_upload`, `manual`), `is_synthetic` flag, random seed, row count, validation status, quality score, and quality report JSON.
4. `consumption_records`: Timestamped operational & resource telemetry with composite unique index `(building_id, dataset_id, timestamp)` and query indexes `(building_id, timestamp)`.
5. `model_runs`: Model version, train/val/test sizes, feature config, evaluation metrics JSON, feature importances, K-Means cluster summary, and Joblib artifact path.
6. `predictions`: Expected electricity, water, and 6 subsystem expectations alongside actuals, residuals, and operational cluster assignment.
7. `anomalies`: Timestamp, affected equipment, severity (`critical`, `high`, `medium`, `low`), score, actual/expected/excess/deviation %, causes, investigation steps, and operator workflow status.
8. `efficiency_assessments`: Aggregated period scores, EUI, WUI, avoidable cost, coverage %, confidence, weights, and methodology disclosure.
9. `recommendations`: Category, affected equipment, problem, evidence, root cause, action, priority, estimated kWh/Litres/INR savings, difficulty, confidence, and status.
10. `reports`: Generated PDF metadata, period boundaries, and safe file reference.
11. `users`: Optional operator account credentials using PBKDF2-HMAC-SHA256 password hashing.

### Double-Counting Prevention
`consumption_records.electricity_kwh` equals the sum of the 6 subsystem kWh columns (`hvac_kwh + lighting_kwh + elevator_kwh + pump_kwh + ventilation_kwh + other_equipment_kwh`), enforced during synthetic generation and CSV preprocessing.
