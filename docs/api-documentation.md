# SmartTower AI — REST API Documentation

Base URL (Local Development): `http://127.0.0.1:8000/api`
Interactive Swagger/OpenAPI Docs: `http://127.0.0.1:8000/docs`

## Endpoints Summary

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service health probe |
| `GET` | `/api/buildings` | List configured buildings |
| `POST` | `/api/buildings` | Create a new building profile |
| `GET` | `/api/buildings/{id}` | Get building profile by ID |
| `PUT` | `/api/buildings/{id}` | Update building configuration, tariffs, weights, thresholds |
| `GET` | `/api/equipment` | List equipment inventory (`?building_id=`) |
| `POST` | `/api/equipment` | Register new equipment asset |
| `GET` | `/api/datasets` | List ingested/synthetic datasets (`?building_id=`) |
| `GET` | `/api/datasets/template` | Download sample CSV upload template |
| `POST` | `/api/datasets/generate` | Generate reproducible synthetic dataset & train pipeline |
| `POST` | `/api/datasets/upload` | Upload, validate, store CSV & optionally train ML |
| `GET` | `/api/datasets/{id}/preview` | Paginated dataset preview (`limit`, `offset`) |
| `POST` | `/api/consumption/manual` | Insert a manual hourly consumption record |
| `GET` | `/api/consumption` | Query raw consumption records with date filters & pagination |
| `GET` | `/api/analytics/overview` | Overall efficiency KPIs, daily chart, distribution, alerts & recs |
| `GET` | `/api/analytics/electricity` | Hourly/daily/weekly/monthly trends, peak load, EUI |
| `GET` | `/api/analytics/water` | Water trends, overnight consumption, potential leak alerts |
| `GET` | `/api/analytics/equipment` | Per-subsystem efficiency, trends & maintenance actions |
| `POST` | `/api/ml/train` | Train RF, LR, Isolation Forest & K-Means models |
| `GET` | `/api/ml/status` | Latest model run status and split sizes |
| `GET` | `/api/ml/metrics` | MAE, RMSE, R², Precision/Recall/F1, feature importances & clusters |
| `POST` | `/api/ml/predict` | Single-point baseline consumption prediction |
| `GET` | `/api/anomalies` | Filterable anomaly alerts & severity counts |
| `PATCH` | `/api/anomalies/{id}/status` | Update status (`open`, `acknowledged`, `resolved`, `dismissed`) |
| `POST` | `/api/efficiency/assess` | Compute & persist efficiency assessment for a period |
| `GET` | `/api/efficiency/summary` | Fetch latest stored efficiency assessment |
| `GET` | `/api/recommendations` | Prioritised recommendations & total estimated savings |
| `PATCH` | `/api/recommendations/{id}/status` | Update status (`open`, `under_review`, `implemented`, `dismissed`) |
| `POST` | `/api/recommendations/scenarios` | Simulate Low/Medium/High/Custom recovery & tariff scenarios |
| `POST` | `/api/reports/generate` | Generate PDF Building Efficiency Report for period |
| `GET` | `/api/reports` | List generated PDF reports |
| `GET` | `/api/reports/{id}/download` | Download generated PDF safely |
| `GET` | `/api/reports/export/csv` | Export analytical dataset & predictions as formula-safe CSV |
