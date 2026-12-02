# SmartTower AI — System Architecture

## 1. Layered Architecture Overview
SmartTower AI separates concerns across seven clean layers:
1. **Data Acquisition Layer**: CSV ingestion, manual entry, reproducible synthetic tower generator, future IoT webhook adapter.
2. **Data Storage Layer**: Normalised relational schema in SQLAlchemy (`buildings`, `equipment`, `datasets`, `consumption_records`, `model_runs`, `predictions`, `anomalies`, `efficiency_assessments`, `recommendations`, `reports`, `users`).
3. **Data Processing Layer**: Validation, cleaning, quality reporting, reconciliation checks, and causal feature engineering (`hour`, `day_of_week`, `is_weekend`, `is_working_hours`, `occupancy_rate`, `temp_diff_c`, causal lags/rolling averages).
4. **Machine Learning Engine**: Random Forest Regressor (primary), Linear Regression & Historical Mean (baselines), Isolation Forest + Residual scoring (anomaly detection), K-Means (operational pattern clustering), Joblib artifact persistence.
5. **Efficiency & Recommendation Engines**: Configurable weighted efficiency scoring, EUI/WUI computation, evidence-based rules, double-count-safe Low/Medium/High savings scenarios.
6. **FastAPI REST API Layer**: Typed Pydantic contracts, Swagger/OpenAPI docs, CORS, rate limiting, ReportLab + Matplotlib PDF service.
7. **React + TypeScript Frontend**: Responsive 12-page analytics suite with Recharts, Tailwind CSS, light/dark themes, and live backend integration.

## 2. System Architecture Diagram

```mermaid
flowchart TB
    subgraph Tower["Commercial Tower Subsystems"]
        HVAC["HVAC Systems"]
        ELEV["Elevators"]
        LIGHT["Lighting"]
        PUMP["Water Pumps"]
        VENT["Ventilation"]
        OTHER["Other Equipment"]
    end

    subgraph Acquisition["Data Acquisition Layer"]
        CSV["CSV Upload & Validation"]
        MAN["Manual Entry"]
        SYN["Synthetic Generator (Seed 42)"]
    end

    subgraph Storage["Data Storage Layer (SQLite / PostgreSQL)"]
        DB[("SQLAlchemy ORM\n11 Normalised Tables")]
    end

    subgraph Processing["Data Processing & Feature Engineering"]
        VAL["Cleaning, Reconciliation & Quality Score"]
        FEAT["Causal Temporal, Weather & Lag Features"]
    end

    subgraph ML["Machine Learning Engine"]
        RF["Random Forest Regressors\n(Electricity, Water, Equipment)"]
        BASE["Linear Regression &\nHistorical Mean Baselines"]
        IF["Isolation Forest +\nResidual Anomaly Detector"]
        KM["K-Means Operational\nPattern Clustering"]
        JOB[("Joblib Model Artifacts")]
    end

    subgraph Analytics["Assessment & Optimisation Engines"]
        EFF["Efficiency Engine\n(50% Elec / 25% Water / 25% Equip)"]
        REC["Evidence-Based Recommendations &\nSavings Scenario Calculator"]
        PDF["ReportLab + Matplotlib PDF Generator"]
    end

    subgraph API["FastAPI REST API (/api/*)"]
        REST["Typed Endpoints, CORS,\nRate Limits & Security Guards"]
    end

    subgraph UI["React + TypeScript Frontend"]
        PAGES["12 Interactive Pages:\nOverview, Electricity, Water, Equipment,\nAnomalies, Optimisation, ML Insights, Reports"]
    end

    Tower --> Acquisition --> Storage --> Processing --> ML
    ML <--> JOB
    ML --> Analytics
    Storage <--> API
    Analytics --> API --> UI
```
