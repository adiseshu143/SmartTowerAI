# SmartTower AI — Requirements Analysis

## 1. Problem Statement
Commercial towers consume substantial amounts of electricity and water across HVAC systems, elevators, lighting, water pumps, ventilation systems, and auxiliary electrical loads. Because subsystems are typically monitored independently, facility teams struggle to detect cross-system inefficiencies, non-working-hour waste, equipment degradation, and cost-saving opportunities.

## 2. Functional Requirements

### 2.1 Building Management (FR-01)
- Configure building profile: name, location, floor count, floor area (m²), operating schedule, maximum occupancy, electricity tariff (₹/kWh), water tariff (₹/L).
- Manage building equipment inventory (HVAC, Lighting, Elevators, Water Pumps, Ventilation, Other Equipment) with rated power/capacity.
- Configure efficiency scoring weights (summing to 100%) and anomaly alert thresholds.

### 2.2 Data Management (FR-02)
- Upload CSV datasets with strict schema, type, timestamp, duplicate, and negative-value validation.
- Manual consumption record entry.
- Reproducible synthetic commercial tower dataset generation (fixed seed = 42, >= 90 days hourly = 2,160+ records) with explicit synthetic-data labelling.
- Preview, inspect, filter, and download sample CSV templates.

### 2.3 Resource & Equipment Monitoring (FR-03)
- Track total electricity (kWh) and water (litres), plus subsystem electricity (HVAC, Lighting, Elevators, Pumps, Ventilation, Other) reconciled against total electricity without double counting.
- Monitor occupancy, indoor/outdoor temperatures (°C), humidity (%), and equipment operating hours.

### 2.4 Machine Learning Analysis (FR-04)
- Predict expected electricity, water, and equipment-level baselines using Random Forest Regression, benchmarked against Linear Regression and historical mean baselines using chronological train/val/test splits without data leakage.
- Detect abnormal consumption using Isolation Forest combined with prediction residuals, scoring severity and evaluating against ground truth (Precision, Recall, F1) on synthetic data.
- Identify operational usage patterns via K-Means clustering.

### 2.5 Efficiency Assessment Engine (FR-05)
- Compute baseline-relative Electricity, Water, Equipment, and weighted Overall Efficiency scores (0–100).
- Compute Energy Use Intensity (EUI, kWh/m²), Water Use Intensity (WUI, L/m²), excess consumption, data coverage, and confidence indicators.
- Explicitly disclose that scores are proposed baseline-relative operational indicators, not official building certifications.

### 2.6 Optimisation Recommendation Engine (FR-06)
- Generate evidence-backed recommendations linked to detected anomalies and excess consumption across HVAC, Lighting, Water, Elevators, Pumps, and Ventilation.
- Compute Low / Medium / High recoverable savings scenarios in ₹ without double-counting equipment savings against total electricity.
- Support operator status workflow (Open, Under Review, Implemented, Dismissed) without autonomous physical actuation.

### 2.7 Report Generation (FR-07)
- Generate downloadable PDF Building Efficiency Reports (via ReportLab & Matplotlib) and CSV analytical exports for the selected assessment period.

## 3. Non-Functional Requirements
- **Usability & Accessibility**: Responsive React UI, light/dark modes, clear empty/loading/error states, synthetic data badges.
- **Security**: Pydantic validation, SQLAlchemy ORM parameterised queries, safe CSV upload limits and path-traversal protection, restricted CORS, rate limiting.
- **Maintainability & Scalability**: Layered FastAPI + SQLAlchemy (SQLite dev / PostgreSQL prod) + decoupled ML & reporting services.
