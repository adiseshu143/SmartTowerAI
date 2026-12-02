# SmartTower AI — Data Flow Documentation

## End-to-End Operational Data Flow

```mermaid
flowchart LR
    U["Facility Engineer / User"] -->|"1. Configure Building & Tariffs"| BAPI["POST /api/buildings"]
    U -->|"2. Upload CSV or Generate 90-Day Synthetic Data"| DAPI["POST /api/datasets/upload or /generate"]
    DAPI -->|"Validate Schema, Types, Negatives, Reconciliation"| PROC["Preprocessing & Quality Report"]
    PROC -->|"Persist Validated Rows"| DB[("consumption_records")]
    U -->|"3. Trigger ML Pipeline"| MLAPI["POST /api/ml/train"]
    DB -->|"Chronological 70/15/15 Split\n(Normal Filter on Train)"| FEAT["Causal Feature Engineering"]
    FEAT -->|"Fit RF, LR, IF, K-Means"| TRAIN["Model Evaluation\n(MAE, RMSE, R², P/R/F1)"]
    TRAIN -->|"Save Models"| ART[("ml_models/*.joblib")]
    TRAIN -->|"Generate Baselines & Residuals"| PRED[("predictions & anomalies")]
    U -->|"4. Assess Efficiency"| EAPI["POST /api/efficiency/assess"]
    PRED --> EFF["Weighted Score + EUI + WUI"]
    EFF --> REC["Recommendation Rules & Savings"]
    REC -->|"Persist Findings"| DB
    U -->|"5. Inspect Dashboards & Download PDF"| RAPI["POST /api/reports/generate"]
    RAPI -->|"ReportLab + Matplotlib"| PDF["Building_Efficiency_Report.pdf"]
```

## Leakage-Free Feature Boundary
- **Allowed Inputs**: `hour`, `day_of_week`, `month`, `is_weekend`, `is_working_hours`, `occupancy`, `occupancy_rate`, `outdoor_temperature_c`, `indoor_temperature_c`, `humidity_percent`, `temp_diff_c`, `equipment_operating_hours`, and strictly causal past lags (`t-1`, `t-24`) when predicting future or batch-evaluating with pre-computed historical averages.
- **Excluded from Inputs**: Current `electricity_kwh`, `water_litres`, subsystem kWh columns, and `is_anomaly_gt` ground-truth labels.
