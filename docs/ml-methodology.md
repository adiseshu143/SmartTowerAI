# SmartTower AI — Machine Learning Methodology

## 1. Leakage-Free Feature Engineering (`feature_engineering.py`)
Every prediction target (`electricity_kwh`, `water_litres`, and 6 subsystem kWh series) is predicted exclusively from exogenous operational, temporal, and environmental drivers:
- Cyclical & calendar features: `hour`, `hour_sin`, `hour_cos`, `day_of_week`, `is_weekend`, `is_working_hours`
- Occupancy & thermal drivers: `occupancy`, `occupancy_rate`, `outdoor_temperature_c`, `indoor_temperature_c`, `temp_diff_c`, `cooling_degree_c`, `humidity_percent`, `equipment_operating_hours`
- Strictly causal exogenous lags: `outdoor_temp_lag1`, `occupancy_lag1`, `occupancy_roll4`

Target values, same-timestamp subsystem kWh columns, and `is_anomaly_gt` are **strictly excluded** from input features.

## 2. Chronological Splitting & Normal-Period Baseline Training
- Data is sorted chronologically and split `70% Train / 15% Validation / 15% Test`.
- Within the training slice, known anomalous periods (when labelled) are excluded so models learn expected **efficient baseline** behaviour rather than absorbing recurring faults as normal.

## 3. Algorithms
- **Primary Regression**: `RandomForestRegressor(n_estimators=120, max_depth=14, min_samples_leaf=3, random_state=42)` trained separately for electricity, water, and each of the 6 equipment subsystems.
- **Comparison Baselines**: `LinearRegression` and Historical Mean Baseline evaluated on the identical chronological test split.
- **Anomaly Detection**: `IsolationForest(n_estimators=200, contamination=0.03)` fitted on contextual + residual features, fused with positive excess-residual deviation thresholds (`>= 20%` default).
- **Operational Pattern Clustering**: `KMeans(n_clusters=5)` on `StandardScaler`-normalised operational state vectors to profile Normal Office Hours, Peak Demand, Weekend Operations, Low-Occupancy Night, and High-Consumption regimes.
