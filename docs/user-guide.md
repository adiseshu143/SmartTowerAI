# SmartTower AI — User Guide

## Getting Started
1. **Landing Page (`/`)**: Review framework overview and click **Launch Live Demo** (or **Get Started: Configure Building**).
2. **Building Setup (`/building-setup`)**: Verify or edit tower details (floors, area, occupancy, operating hours, electricity/water tariffs) and inspect/add subsystem equipment.
3. **Data Hub (`/data-management`)**:
   - Use **Demo Mode** (pre-loaded 90-day synthetic dataset, seed 42), generate a custom synthetic dataset, enter manual hourly readings, or drag-and-drop a `.csv` matching the downloadable sample template.
4. **Overview Dashboard (`/dashboard`)**: Inspect Overall Efficiency Score, Electricity & Water totals, Avoidable Cost, Actual vs Expected chart, Subsystem Distribution, Recent Alerts, and Top Recommendations. Use the top bar to switch buildings or filter by date range.
5. **Electricity & Water Analytics (`/electricity`, `/water`)**: Switch granularities (`hourly`/`daily`/`weekly`/`monthly`), examine 24-hour load profiles, and review overnight water flow & potential leak alerts.
6. **Equipment Monitoring (`/equipment`)**: Inspect individual performance across HVAC, Lighting, Elevators, Water Pumps, Ventilation, and Auxiliary Equipment.
7. **Anomaly Detection (`/anomalies`)**: Filter alerts by severity or status, review possible root causes and suggested checks, and acknowledge/resolve alerts.
8. **Optimisation Centre (`/optimisation`)**: Review prioritised interventions, update workflow status, and run Low / Medium / High / Custom recovery simulations in the Savings Calculator.
9. **ML Model Insights (`/ml-insights`)**: Review Random Forest vs Linear Regression & Historical Mean benchmarks, Isolation Forest Precision/Recall/F1, feature importances, K-Means clusters, and trigger model retraining.
10. **Reports (`/reports`) & Settings (`/settings`)**: Generate downloadable PDF Building Efficiency Reports for any selected period, export analytical CSVs, adjust scoring weights (must sum to 100%), and toggle Light/Dark mode.
