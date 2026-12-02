# IMPLEMENTATION_PLAN.md — SmartTower AI

## Phase Breakdown & Verification Criteria

### Phase 1–3: Requirements, Architecture & Project Initialization
- Create `MASTER_PROJECT_PROMPT.md`, `PROJECT_CONTEXT.md`, `IMPLEMENTATION_PLAN.md`, `TASK_TRACKER.md`.
- Establish layered folder structure (`frontend/`, `backend/`, `data/`, `ml_models/`, `scripts/`, `reports/`, `docs/`, `submission/`).
- Write architecture and requirements documentation (`docs/requirements.md`, `docs/system-architecture.md`, `docs/data-flow.md`).
- Initialize Python venv in `backend/.venv` and install verified compatible dependencies.

### Phase 4–6A: Database & Core ML Pipeline
- Implement SQLAlchemy database engine and normalised models (`buildings`, `equipment`, `datasets`, `consumption_records`, `model_runs`, `predictions`, `anomalies`, `efficiency_assessments`, `recommendations`, `reports`, `users`).
- Implement reproducible synthetic data generator (`seed=42`, 90 days = 2,160 hourly rows, realistic weekday/weekend/weather/occupancy profiles, 6 distinct injected anomaly scenarios with ground truth).
- Implement data preprocessing, validation, quality scoring, and causal feature engineering (`preprocessing.py`, `feature_engineering.py`).
- Implement ML training & inference:
  - Random Forest Regressor (primary) vs Linear Regression & Historical Mean baselines for Electricity, Water, and 6 Equipment subsystems.
  - Chronological splits, normal-period training filter, Joblib artifact persistence.
  - Isolation Forest + residual deviation severity classification evaluated against ground truth (Precision, Recall, F1).
  - K-Means operational usage pattern clustering.
- Implement Efficiency Assessment Engine (configurable weights summing to 100%, EUI, WUI, data coverage, zero/missing guards).
- Implement Evidence-Based Recommendation Engine + Low/Medium/High Savings Calculator (double-count-safe).
- Implement ReportLab + Matplotlib PDF generator for Building Efficiency Reports and Model Evaluation Reports.

### Phase 6B: FastAPI REST API
- Build all endpoints under `/api/*`: health, buildings, equipment, datasets (upload/generate/preview/template), consumption, analytics (overview/electricity/water/equipment), ml (train/status/metrics/predict), anomalies, efficiency, recommendations, reports (generate/list/download/csv).
- Add security middleware: restricted CORS, CSV validation, size limits, path traversal protection, rate limiting, structured error handling.

### Phase 4/7: Frontend UI/UX & Full Integration
- Initialize Vite + React + TypeScript + Tailwind CSS + Framer Motion + Recharts + Lucide React + Axios.
- Implement Design System (Inter/Manrope, Light/Dark mode, Demo Mode synthetic badge, responsive sidebar + topbar).
- Implement all 12 pages connected to live FastAPI endpoints:
  1. Landing Page
  2. Building Setup
  3. Overview Dashboard
  4. Electricity Analytics
  5. Water Analytics
  6. Equipment Monitoring (HVAC, Elevators, Lighting, Pumps, Ventilation, Other)
  7. Anomaly Detection
  8. Optimisation Centre (with interactive scenario calculator)
  9. Data Management (CSV drag-drop upload, preview, manual entry, synthetic generator, template download)
  10. ML Model Insights (metrics, actual vs predicted, feature importance, anomaly evaluation, retrain)
  11. Reports (period selector, preview, PDF & CSV downloads, history)
  12. Settings (tariffs, efficiency weights, alert thresholds, theme)

### Phase 8–10: Testing, Security Audit, Performance Optimization
- Run comprehensive `pytest` suite (preprocessing, ML, efficiency, recommendations, API endpoints, security checks).
- Run `vitest` + React Testing Library frontend tests + production `vite build`.
- Perform live browser verification across all pages, interactive flows, and capture genuine screenshots.

### Phase 11–12: Documentation & Final Submission Package
- Complete all 17 `docs/*.md` files and `README.md`.
- Generate `System_Architecture.png` and `Project_Workflow.png`.
- Generate `SmartTower_AI_Technical_Proposal.pdf` & `.docx`, `Building_Efficiency_Report.pdf`, `Model_Evaluation_Report.pdf`, `Sample_Building_Dataset.csv`, and `Application_Screenshots/` inside `submission/`.
