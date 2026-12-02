# SmartTower AI — Machine Learning Model Evaluation

## Evaluation Protocol
- **Dataset**: 90-day hourly synthetic commercial tower benchmark (`2,160` records, seed `42`).
- **Chronological Split**: `1,512` Train (70%) / `324` Validation (15%) / `324` Test (15%).
- **Leakage Prevention**: Prediction inputs exclude current electricity, water, subsystem kWh, and ground-truth anomaly columns. Training fits only on normal operating rows in the training slice.

## 1. Regression Performance (Normal Test Split, `324` Test Window)

| Target | Model | MAE | RMSE | R² |
|---|---|---|---|---|
| Total Electricity (`kWh`) | **Random Forest (Primary)** | **4.366** | **6.523** | **0.9991** |
| Total Electricity (`kWh`) | Linear Regression (Baseline) | 9.757 | 12.359 | 0.9969 |
| Total Electricity (`kWh`) | Historical Mean (Baseline) | 211.195 | 221.760 | -0.0001 |
| Total Water (`Litres`) | **Random Forest (Primary)** | **40.630** | **65.759** | **0.9979** |
| Total Water (`Litres`) | Linear Regression (Baseline) | 61.169 | 77.803 | 0.9970 |
| Total Water (`Litres`) | Historical Mean (Baseline) | 1325.611 | 1426.592 | -0.0012 |

### Equipment Subsystem Random Forest (Test Normal)
- **HVAC (`hvac_kwh`)**: MAE `3.258 kWh`, RMSE `5.031 kWh`, R² `0.9979`
- **Lighting (`lighting_kwh`)**: MAE `1.279 kWh`, RMSE `1.800 kWh`, R² `0.9973`
- **Elevators (`elevator_kwh`)**: MAE `1.048 kWh`, RMSE `1.490 kWh`, R² `0.9959`
- **Water Pumps (`pump_kwh`)**: MAE `0.758 kWh`, RMSE `1.005 kWh`, R² `0.9925`
- **Ventilation (`ventilation_kwh`)**: MAE `1.117 kWh`, RMSE `1.505 kWh`, R² `0.9950`
- **Other Equipment (`other_equipment_kwh`)**: MAE `1.378 kWh`, RMSE `1.824 kWh`, R² `0.9927`

## 2. Anomaly Detection (Isolation Forest + Residual Thresholds)
Evaluated against injected synthetic ground truth (`82` total anomalous hours):
- **Overall (Full 2,160 hours)**: Precision `1.0000`, Recall `0.9878`, F1-Score `0.9939` (`TP = 81, FP = 0, FN = 1`).
- **Chronological Test Split**: Precision `1.0000`, Recall `0.9643`, F1-Score `0.9818` (`TP = 27, FP = 0, FN = 1`).

## 3. K-Means Operational Pattern Clusters (`k = 5`)
- **Peak Demand Hours**: `35.56%` (`768` hrs) — Avg `530.93 kWh`, `2,962.27 L`, `69.0%` occupancy
- **Weekend Operations (2)**: `17.22%` (`372` hrs) — Avg `78.83 kWh`, `116.77 L`, `4.7%` occupancy
- **Low-Occupancy Night / Off-Hours (2)**: `11.85%` (`256` hrs) — Avg `71.79 kWh`, `103.83 L`, `2.8%` occupancy
- **Low-Occupancy Night / Off-Hours**: `23.70%` (`512` hrs) — Avg `68.58 kWh`, `154.08 L`, `2.0%` occupancy
- **Weekend Operations**: `11.67%` (`252` hrs) — Avg `67.95 kWh`, `130.33 L`, `0.9%` occupancy
