# SmartTower AI

**ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower**

SmartTower AI is a full-stack, data-driven web platform built with **FastAPI**, **SQLAlchemy**, **Scikit-learn**, **ReportLab**, and **React + TypeScript + Tailwind CSS**. It centralises commercial tower electricity, water, occupancy, weather, and subsystem equipment telemetry to predict expected consumption baselines, detect operational anomalies, score efficiency, estimate recoverable cost savings, and export downloadable PDF assessment reports.

---

## Core Capabilities
- **Normalised Relational Storage (11 Tables)**: SQLite (local dev) and PostgreSQL-compatible SQLAlchemy 2.0 schema (`buildings`, `equipment`, `datasets`, `consumption_records`, `model_runs`, `predictions`, `anomalies`, `efficiency_assessments`, `recommendations`, `reports`, `users`).
- **Data Hub**: Drag-and-drop CSV upload with strict validation & quality scoring, manual hourly record entry, downloadable CSV template, and reproducible 90-day synthetic dataset generation (`seed=42`, `2,160` hourly rows with 6 injected fault scenarios).
- **Leakage-Free Machine Learning Engine**:
  - **Random Forest Regressors** (primary) vs **Linear Regression** & **Historical Mean** baselines for Electricity, Water, and 6 electrical subsystems (`HVAC`, `Lighting`, `Elevators`, `Water Pumps`, `Ventilation`, `Other`).
  - **Isolation Forest + Residual Thresholds** for anomaly detection (`Precision=1.00`, `Recall=0.9878`, `F1=0.9939` on synthetic benchmark).
  - **K-Means Clustering** (`k=5`) for operational usage pattern discovery.
- **Efficiency & Optimisation Engines**: Baseline-relative weighted efficiency indicator (50% Electricity / 25% Water / 25% Equipment), EUI & WUI, evidence-based recommendations requiring engineer review, and Low/Medium/High/Custom savings scenarios without double counting.
- **Downloadable Reporting**: ReportLab + Matplotlib PDF reports and formula-injection-safe CSV exports.

---

## Quick Start (Windows PowerShell)

```powershell
# 1. One-time setup (creates backend venv, installs Python & npm deps, seeds demo DB & ML models)
.\scripts\setup_local.ps1

# 2. Launch Backend (http://127.0.0.1:8000) & Frontend (http://localhost:5173)
.\scripts\run_demo.ps1
```

Or run manually:
```powershell
# Terminal 1 — Backend
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Swagger API Docs: `http://127.0.0.1:8000/docs`

---

## Documentation & Submission Bundle
- Comprehensive technical documentation in [`docs/`](docs/)
- Assignment deliverables (Technical Proposal PDF/DOCX, Building Efficiency PDF, Model Evaluation PDF, Diagrams, Sample CSV, and Application Screenshots) in [`submission/`](submission/)

> **Demonstration Disclosure**: Default tower parameters (`SmartTower Commercial Complex`, Hyderabad, 20 floors, 25,000 m², ₹8/kWh, ₹0.08/L) and the 90-day dataset (`seed=42`) are hypothetical synthetic demonstration inputs clearly labelled throughout the UI and reports. Efficiency indicators are baseline-relative operational metrics, not official certifications (LEED/IGBC/BEE).
