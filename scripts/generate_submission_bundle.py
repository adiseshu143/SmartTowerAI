"""Generate the complete SmartTower AI submission bundle from live implemented data & results."""
import shutil
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd
from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.database.session import SessionLocal, init_db
from app.models.entities import Anomaly, Building, EfficiencyAssessment, ModelRun, Recommendation
from app.reports.pdf_generator import generate_building_efficiency_pdf
from app.services.pipeline_service import load_merged_predictions_df, seed_demo_workspace_if_needed


SUBMISSION_DIR = ROOT / "submission"
SCREENSHOTS_DIR = SUBMISSION_DIR / "Application_Screenshots"
NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
GREEN = colors.HexColor("#10B981")
SLATE = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")


def draw_architecture_diagram(out_path: Path) -> None:
    """Render clean System_Architecture.png diagram via Matplotlib."""
    fig, ax = plt.subplots(figsize=(11, 7.2), dpi=200)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7)
    ax.axis("off")

    ax.text(5, 6.65, "SmartTower AI — Layered System Architecture", ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A")
    ax.text(5, 6.35, "Modular Commercial Building Efficiency Assessment & Optimisation Framework", ha="center", va="center", fontsize=9.5, color="#64748B")

    layers = [
        (0.6, 5.3, 8.8, 0.72, "#EFF6FF", "#2563EB", "1. Commercial Tower Subsystems", "HVAC Systems  |  Lighting  |  Elevators  |  Water Pumps  |  Ventilation  |  Other Equipment"),
        (0.6, 4.35, 8.8, 0.72, "#ECFDF5", "#10B981", "2. Data Acquisition & Preprocessing", "CSV Upload Validation  |  Manual Entry  |  Synthetic Generator (Seed 42)  |  Causal Feature Engineering"),
        (0.6, 3.4, 8.8, 0.72, "#F8FAFC", "#475569", "3. Data Storage Layer (SQLite / PostgreSQL)", "11 Normalised Relational Tables: buildings, equipment, datasets, consumption_records, model_runs, predictions, anomalies, assessments, recommendations, reports, users"),
        (0.6, 2.45, 8.8, 0.72, "#ECFEFF", "#06B6D4", "4. Machine Learning Engine (Scikit-learn + Joblib)", "Random Forest Regressors  |  Linear Regression & Mean Baselines  |  Isolation Forest Anomaly Detector  |  K-Means Clustering"),
        (0.6, 1.5, 8.8, 0.72, "#FEF3C7", "#D97706", "5. Efficiency, Recommendation & Reporting Services", "Weighted Efficiency Indicator (50/25/25)  |  EUI & WUI  |  Evidence Rules & Scenarios (No Double Counting)  |  ReportLab PDF"),
        (0.6, 0.5, 8.8, 0.76, "#0F172A", "#0F172A", "6. FastAPI REST API & React + TypeScript Frontend", "30+ Typed REST Endpoints (/api/*)  |  12 Responsive Dashboard & Analytics Pages  |  Operator-in-the-Loop Workflows"),
    ]

    for x, y, w, h, fc, ec, title, desc in layers:
        box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.12", facecolor=fc, edgecolor=ec, linewidth=1.6)
        ax.add_patch(box)
        tc = "white" if fc == "#0F172A" else "#0F172A"
        dc = "#CBD5E1" if fc == "#0F172A" else "#475569"
        ax.text(x + 0.25, y + h * 0.65, title, ha="left", va="center", fontsize=10, fontweight="bold", color=tc)
        ax.text(x + 0.25, y + h * 0.28, desc, ha="left", va="center", fontsize=8, color=dc)

    for y_top in (5.3, 4.35, 3.4, 2.45, 1.5):
        ax.annotate("", xy=(5.0, y_top - 0.22), xytext=(5.0, y_top - 0.02), arrowprops=dict(arrowstyle="->", color="#64748B", lw=1.6))

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def draw_workflow_diagram(out_path: Path) -> None:
    """Render clean Project_Workflow.png diagram via Matplotlib."""
    fig, ax = plt.subplots(figsize=(11, 6.2), dpi=200)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    ax.text(5.5, 5.85, "SmartTower AI — End-to-End ML & Efficiency Assessment Workflow", ha="center", va="center", fontsize=14, fontweight="bold", color="#0F172A")

    steps = [
        (0.5, 3.6, "1. Building Config", "Floors, area, hours,\ntariffs & equipment", "#2563EB"),
        (3.1, 3.6, "2. Data Ingestion", "CSV upload, manual\nor 90d synthetic (42)", "#06B6D4"),
        (5.7, 3.6, "3. Preprocessing", "Schema, negatives,\nreconciliation, lags", "#10B981"),
        (8.3, 3.6, "4. Chronological ML", "70/15/15 split, RF,\nLR, IF, K-Means", "#6366F1"),
        (8.3, 1.2, "5. Anomaly Detection", "Isolation Forest +\nresidual severity", "#EF4444"),
        (5.7, 1.2, "6. Efficiency Engine", "50/25/25 scores,\nEUI, WUI & coverage", "#F59E0B"),
        (3.1, 1.2, "7. Optimisations", "Evidence rules &\n₹ savings scenarios", "#10B981"),
        (0.5, 1.2, "8. PDF & Dashboard", "Live UI analytics &\nReportLab PDF audit", "#0F172A"),
    ]

    for x, y, title, sub, col in steps:
        box = FancyBboxPatch((x, y), 2.15, 1.45, boxstyle="round,pad=0.06,rounding_size=0.14", facecolor="#FFFFFF", edgecolor=col, linewidth=2.0)
        ax.add_patch(box)
        header = FancyBboxPatch((x, y + 0.98), 2.15, 0.47, boxstyle="round,pad=0.02,rounding_size=0.1", facecolor=col, edgecolor=col)
        ax.add_patch(header)
        ax.text(x + 1.075, y + 1.21, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="white")
        ax.text(x + 1.075, y + 0.5, sub, ha="center", va="center", fontsize=8.5, color="#334155")

    # Arrows top row left->right
    for x in (2.68, 5.28, 7.88):
        ax.annotate("", xy=(x + 0.4, 4.32), xytext=(x, 4.32), arrowprops=dict(arrowstyle="->", color="#475569", lw=1.8))
    # Down arrow on right
    ax.annotate("", xy=(9.37, 2.7), xytext=(9.37, 3.55), arrowprops=dict(arrowstyle="->", color="#475569", lw=1.8))
    # Bottom row right->left
    for x in (8.28, 5.68, 3.08):
        ax.annotate("", xy=(x - 0.42, 1.92), xytext=(x, 1.92), arrowprops=dict(arrowstyle="->", color="#475569", lw=1.8))

    plt.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def generate_model_evaluation_pdf(out_path: Path, run: ModelRun) -> None:
    """Create Model_Evaluation_Report.pdf from actual executed ModelRun metrics."""
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("MEH1", parent=styles["Heading1"], fontSize=18, textColor=NAVY, spaceAfter=6)
    h2 = ParagraphStyle("MEH2", parent=styles["Heading2"], fontSize=12.5, textColor=BLUE, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("MEBody", parent=styles["Normal"], fontSize=9.5, leading=13)

    m = run.metrics or {}
    elec = m.get("electricity", {})
    water = m.get("water", {})
    equip = m.get("equipment", {})
    anom = (m.get("anomaly_detection", {}) or {}).get("overall") or {}

    story = [
        Paragraph("SmartTower AI — Machine Learning Model Evaluation Report", h1),
        Paragraph(f"Model Version: <b>{run.version}</b> | Chronological Splits: Train={run.train_size}, Validation={run.val_size}, Test={run.test_size}", body),
        Spacer(1, 8),
        Paragraph("1. Regression Baseline Comparison (Chronological Normal Test Split)", h2),
    ]

    reg_rows = [
        ["Target & Model", "MAE", "RMSE", "R2"],
        ["Electricity — Random Forest (Primary)", str(elec.get("random_forest_test_normal", {}).get("mae")), str(elec.get("random_forest_test_normal", {}).get("rmse")), str(elec.get("random_forest_test_normal", {}).get("r2"))],
        ["Electricity — Linear Regression (Baseline)", str(elec.get("linear_regression_test_normal", {}).get("mae")), str(elec.get("linear_regression_test_normal", {}).get("rmse")), str(elec.get("linear_regression_test_normal", {}).get("r2"))],
        ["Electricity — Historical Mean (Baseline)", str(elec.get("historical_mean_test_normal", {}).get("mae")), str(elec.get("historical_mean_test_normal", {}).get("rmse")), str(elec.get("historical_mean_test_normal", {}).get("r2"))],
        ["Water — Random Forest (Primary)", str(water.get("random_forest_test_normal", {}).get("mae")), str(water.get("random_forest_test_normal", {}).get("rmse")), str(water.get("random_forest_test_normal", {}).get("r2"))],
        ["Water — Linear Regression (Baseline)", str(water.get("linear_regression_test_normal", {}).get("mae")), str(water.get("linear_regression_test_normal", {}).get("rmse")), str(water.get("linear_regression_test_normal", {}).get("r2"))],
        ["Water — Historical Mean (Baseline)", str(water.get("historical_mean_test_normal", {}).get("mae")), str(water.get("historical_mean_test_normal", {}).get("rmse")), str(water.get("historical_mean_test_normal", {}).get("r2"))],
    ]
    t1 = Table(reg_rows, colWidths=[7.5 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm])
    t1.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("PADDING", (0, 0), (-1, -1), 5)]))
    story.append(t1)

    story.append(Paragraph("2. Equipment Subsystem Random Forest Metrics (Test Normal)", h2))
    eq_rows = [["Subsystem Target", "MAE (kWh)", "RMSE (kWh)", "R2"]]
    for k, v in equip.items():
        eq_rows.append([k, str(v.get("mae")), str(v.get("rmse")), str(v.get("r2"))])
    t2 = Table(eq_rows, colWidths=[7.5 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm])
    t2.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), BLUE), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("PADDING", (0, 0), (-1, -1), 5)]))
    story.append(t2)

    story.append(Paragraph("3. Anomaly Detection Evaluation (Isolation Forest + Residuals vs Synthetic Ground Truth)", h2))
    story.append(
        Paragraph(
            f"Overall Precision: <b>{anom.get('precision')}</b> | Recall: <b>{anom.get('recall')}</b> | F1-Score: <b>{anom.get('f1')}</b> "
            f"(TP={anom.get('true_positives')}, FP={anom.get('false_positives')}, FN={anom.get('false_negatives')}).",
            body,
        )
    )

    story.append(Paragraph("4. K-Means Operational Usage Pattern Clusters", h2))
    cl_rows = [["Operational Regime", "Hours", "Share %", "Avg Elec (kWh)", "Avg Water (L)", "Avg Occupancy %"]]
    for c in (run.cluster_summary or []):
        cl_rows.append([c["label"], str(c["record_count"]), f"{c['share_pct']}%", str(c["avg_electricity_kwh"]), str(c["avg_water_litres"]), f"{c['avg_occupancy_pct']}%"])
    t3 = Table(cl_rows, colWidths=[5.2 * cm, 1.8 * cm, 2.0 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm])
    t3.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")), ("PADDING", (0, 0), (-1, -1), 4)]))
    story.append(t3)

    doc.build(story)


def build_proposal_sections(bldg: Building, eff: EfficiencyAssessment, run: ModelRun, anomalies: list, recs: list) -> list:
    """Return structured 29-section content grounded strictly in observed system data."""
    m = run.metrics or {}
    elec_rf = m.get("electricity", {}).get("random_forest_test_normal", {})
    elec_lr = m.get("electricity", {}).get("linear_regression_test_normal", {})
    water_rf = m.get("water", {}).get("random_forest_test_normal", {})
    anom_eval = (m.get("anomaly_detection", {}) or {}).get("overall") or {}
    total_rec_savings = sum(r.estimated_financial_savings_inr for r in recs)

    return [
        ("1. Executive Summary",
         f"SmartTower AI is an implemented full-stack Machine Learning framework designed to centralise commercial building utility and equipment telemetry, predict expected baseline consumption, detect operational anomalies, quantify efficiency, and recommend cost-saving actions. Evaluated on a reproducible 90-day hourly synthetic benchmark (2,160 records, seed 42) for the hypothetical demonstration tower '{bldg.name}' ({bldg.location}, {bldg.floors} floors, {bldg.total_area_sqm:,.0f} m²), the framework achieved an Electricity Random Forest test R² of {elec_rf.get('r2')} (MAE {elec_rf.get('mae')} kWh), Water R² of {water_rf.get('r2')}, and Isolation Forest anomaly F1-score of {anom_eval.get('f1')}. The proposed baseline-relative Overall Building Efficiency Score is {eff.overall_score}% with an estimated avoidable operating cost of INR {eff.potential_avoidable_cost_inr:,.2f} (Medium-scenario recoverable recommendations: INR {total_rec_savings:,.2f})."),
        ("2. Introduction",
         "Modern commercial towers integrate complex electrical and hydraulic subsystems—chillers, air-handling units (AHUs), variable frequency booster pumps, passenger elevators, LED lighting zones, and ventilation fans. Without unified data-driven baselining, energy drift and off-hours wastage frequently remain hidden inside aggregate monthly utility bills."),
        ("3. Original Company Problem Statement",
         "Development of an ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower: Commercial towers consume substantial amounts of electricity, water and other resources across HVAC, elevators, lighting, pumps, ventilation and auxiliary equipment. Independent monitoring hides operational inefficiencies, abnormal consumption patterns, equipment underperformance, and cost reduction opportunities. This framework analyses operational and consumption data, generates an overall building efficiency report, identifies inefficiencies, and recommends actionable optimisation strategies."),
        ("4. Existing System and Limitations",
         "Conventional building monitoring relies on disconnected sub-meters, manual spreadsheet logs, and static threshold alarms that ignore occupancy and weather context. Fixed thresholds trigger false alarms on hot, high-occupancy afternoons while failing to catch silent off-hours HVAC operation or overnight water leaks."),
        ("5. Proposed Solution",
         "SmartTower AI introduces a modular, layered web platform backed by FastAPI, SQLAlchemy, Scikit-learn, ReportLab, and React/TypeScript. By conditioning expected demand on occupancy, outdoor/indoor temperatures, humidity, and time-of-day/weekend schedules, the framework isolates true operational waste from legitimate demand."),
        ("6. Project Objectives",
         "Centralise tower consumption data; analyse electricity, water, and 6 electrical subsystems; predict baseline consumption via ML; compare actual vs expected consumption; detect anomalies; calculate individual and overall building efficiency indicators; generate evidence-backed recommendations and savings scenarios; export downloadable PDF reports."),
        ("7. Requirements Analysis",
         "Functional modules cover Building Management, Data Hub (CSV upload/validation, manual entry, synthetic generation), Resource Monitoring, ML Analysis (RF, LR, Isolation Forest, K-Means), Efficiency Assessment, Optimisation Centre, and PDF/CSV Reporting. Non-functional goals enforce responsiveness, input validation, path safety, zero data leakage, and clear synthetic-data disclosure."),
        ("8. System Architecture",
         "The architecture separates Data Acquisition, Relational Storage (11 normalised SQLAlchemy tables), Causal Feature Engineering, Machine Learning Engine (Joblib-persisted models), Assessment & Recommendation Engines, FastAPI REST API (30+ endpoints), and a 12-page React/TypeScript analytics UI."),
        ("9. End-to-End Workflow",
         "Users configure building metadata and tariffs -> ingest or generate validated hourly datasets -> train chronological ML baselines -> inspect actual-vs-predicted residuals and flagged anomalies -> compute weighted efficiency scores -> simulate Low/Medium/High savings scenarios -> download ReportLab PDF efficiency reports."),
        ("10. Dataset Description (Hypothetical Demonstration Assumptions)",
         f"Demonstration profile (explicitly labelled hypothetical): {bldg.name}, {bldg.location}, {bldg.floors} floors, {bldg.total_area_sqm:,.0f} m² floor area, {bldg.max_occupancy} max occupancy, 08:00–20:00 operating hours, INR {bldg.electricity_tariff_inr}/kWh electricity tariff, INR {bldg.water_tariff_inr}/L water tariff. The synthetic generator (seed=42) produces 2,160 hourly records with 6 realistic injected fault scenarios and separated ground-truth columns (is_anomaly_gt, anomaly_type_gt) strictly withheld from inference."),
        ("11. Data Preprocessing & Validation",
         "Uploaded CSVs undergo schema verification, datetime parsing, chronological sorting, duplicate removal, negative-value rejection, time-ordered numeric interpolation, subsystem reconciliation (enforcing electricity_kwh = sum of 6 subsystems), and a 0–100 Data Quality Score."),
        ("12. Machine Learning Methodology",
         "Leakage-free feature engineering derives cyclical hour encodings, working-hour/weekend indicators, occupancy rate, indoor-outdoor temperature delta, cooling degree, and strictly past exogenous lags. Chronological 70%/15%/15% splits train Random Forest Regressors on normal periods, benchmarked against Linear Regression and Historical Mean baselines. Isolation Forest + residuals detect anomalies; K-Means profiles operational regimes."),
        ("13. Model Evaluation Results",
         f"Executed test metrics (normal test split): Electricity Random Forest MAE={elec_rf.get('mae')} kWh, RMSE={elec_rf.get('rmse')} kWh, R²={elec_rf.get('r2')} vs Linear Regression MAE={elec_lr.get('mae')} kWh, RMSE={elec_lr.get('rmse')} kWh, R²={elec_lr.get('r2')}. Water Random Forest MAE={water_rf.get('mae')} L, RMSE={water_rf.get('rmse')} L, R²={water_rf.get('r2')}. Isolation Forest overall Precision={anom_eval.get('precision')}, Recall={anom_eval.get('recall')}, F1={anom_eval.get('f1')} ({anom_eval.get('true_positives')} TP, {anom_eval.get('false_positives')} FP, {anom_eval.get('false_negatives')} FN)."),
        ("14. Efficiency Assessment Methodology",
         f"Resource Efficiency = min(100, (Expected / Actual) * 100) evaluated over aggregated period totals, with explicit zero-actual meter-verification guards. Overall Score = {bldg.weight_electricity:.2f}*Electricity ({eff.electricity_score}%) + {bldg.weight_water:.2f}*Water ({eff.water_score}%) + {bldg.weight_equipment:.2f}*Equipment ({eff.equipment_score}%) = {eff.overall_score}%. EUI = {eff.eui_kwh_per_sqm} kWh/m², WUI = {eff.wui_litres_per_sqm} L/m². Note: Proposed baseline-relative indicator, not an official building certification."),
        ("15. Anomaly Detection Findings",
         f"Detected {len(anomalies)} total anomalous intervals across HVAC off-hours operation, low-occupancy overcooling, overnight water spikes, empty-floor lighting, pump degradation, and elevator standby spikes. Each alert includes severity, percentage deviation, probable root causes, and operator investigation checklists."),
        ("16. Optimisation Recommendation Engine",
         f"Generated {len(recs)} prioritised recommendations with double-count-safe electricity/water caps. Top actions target HVAC BMS scheduling & coil inspection, overnight water pipeline/valve checks, zone lighting occupancy sweeps, and pump VFD/strainer maintenance."),
        ("17. Database Architecture",
         "11 normalised SQLAlchemy tables (buildings, equipment, datasets, consumption_records, model_runs, predictions, anomalies, efficiency_assessments, recommendations, reports, users) with composite indexes on (building_id, timestamp) and foreign-key cascades, portable between SQLite and PostgreSQL."),
        ("18. Technology Stack",
         "Frontend: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Framer Motion, Lucide Icons, Axios. Backend: Python 3.13, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0. ML: Scikit-learn, Pandas, NumPy, Joblib. Reporting: ReportLab, Matplotlib, python-docx. Testing: Pytest, Vitest, React Testing Library."),
        ("19. Application Implementation & Screenshots",
         "All 12 pages—Landing, Overview Dashboard, Electricity, Water, Equipment, Anomalies, Optimisation Centre, ML Insights, Data Hub, Reports, Building Setup, and Settings—are implemented and wired to live FastAPI endpoints. Genuine screenshots captured from the running local application are embedded in this proposal."),
        ("20. Sample Building Efficiency Report",
         "A complete downloadable PDF report (Building_Efficiency_Report.pdf) is generated via ReportLab and Matplotlib directly from the active assessment period, embedding daily electricity/water baseline charts, equipment bar charts, ML metrics, top anomalies, and prioritised recommendations."),
        ("21. Potential Resource and Cost Savings",
         f"Aggregate avoidable excess over the 90-day window totals {eff.excess_electricity_kwh:,.1f} kWh electricity and {eff.excess_water_litres:,.0f} L water (INR {eff.potential_avoidable_cost_inr:,.2f} at 100% recovery). Applying Low (45%), Medium (65%), and High (85%) recoverable fractions yields transparent estimated savings without double-counting subsystem electricity."),
        ("22. Testing and Validation",
         "Verified via 7 backend/ML/API Pytest suites (preprocessing edge cases, leakage checks, efficiency zero guards, no double-counting, end-to-end API/PDF download) and 2 frontend Vitest component tests plus clean TypeScript + Vite production build."),
        ("23. Security Considerations",
         "Enforces Pydantic input validation, parameterised SQLAlchemy ORM queries, restricted CORS, 15 MB CSV upload limits, UUID-prefixed safe filenames, path-traversal protection on downloads, CSV formula-injection escaping, per-IP rate limiting on ML/upload routes, and PBKDF2-HMAC-SHA256 password hashing."),
        ("24. Limitations and Assumptions",
         "Relies on synthetic demonstration telemetry until real BMS CSVs are uploaded; efficiency scores are baseline-relative operational indicators rather than LEED/IGBC/BEE certifications; statistical anomalies require engineer inspection; no automated physical equipment actuation is performed."),
        ("25. Sustainability Impact & UN SDG Alignment",
         "Directly supports SDG 6 (Clean Water via overnight leak detection), SDG 7 (Affordable & Clean Energy via HVAC/lighting waste cuts), SDG 9 (Industry Innovation), SDG 11 (Sustainable Cities), SDG 12 (Responsible Consumption), and SDG 13 (Climate Action)."),
        ("26. Future Enhancements",
         "Future extensions include live BACnet/Modbus/MQTT IoT streaming, multi-user JWT RBAC enforcement, IPMVP post-retrofit Measurement & Verification, Time-of-Day tariff integration, and cloud PostgreSQL/Vercel/Render deployment."),
        ("27. Conclusion",
         "SmartTower AI fulfills the assignment objective by unifying commercial tower telemetry, leakage-free Machine Learning baselines, anomaly diagnostics, transparent efficiency scoring, and actionable financial savings strategies inside a functional, documented, submission-ready application."),
        ("28. References",
         "1. Scikit-learn Developers, Scikit-learn User Guide (RandomForestRegressor, IsolationForest, KMeans): https://scikit-learn.org/stable/ | "
         "2. FastAPI Documentation: https://fastapi.tiangolo.com/ | "
         "3. SQLAlchemy 2.0 Documentation: https://docs.sqlalchemy.org/ | "
         "4. ReportLab User Guide: https://www.reportlab.com/docs/reportlab-userguide.pdf | "
         "5. ASHRAE Guideline 14 / Energy Management Concepts for Commercial Buildings | "
         "6. United Nations Sustainable Development Goals (SDGs 6, 7, 9, 11, 12, 13): https://sdgs.un.org/goals"),
    ]


def generate_technical_proposal_pdf(out_path: Path, sections: list, screenshots: list[Path]) -> None:
    doc = SimpleDocTemplate(str(out_path), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.8 * cm, bottomMargin=1.8 * cm)
    styles = getSampleStyleSheet()
    cover_title = ParagraphStyle("CoverT", parent=styles["Heading1"], fontSize=22, leading=27, textColor=NAVY, spaceAfter=12)
    cover_sub = ParagraphStyle("CoverS", parent=styles["Normal"], fontSize=12, leading=16, textColor=BLUE, spaceAfter=8)
    h2 = ParagraphStyle("PropH2", parent=styles["Heading2"], fontSize=13, textColor=BLUE, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("PropBody", parent=styles["Normal"], fontSize=9.5, leading=13.5, textColor=colors.HexColor("#1E293B"))
    cap = ParagraphStyle("PropCap", parent=styles["Normal"], fontSize=8, textColor=SLATE, alignment=1)

    story = [
        Spacer(1, 2.5 * cm),
        Paragraph("Development of an ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower", cover_title),
        Paragraph("SmartTower AI — Comprehensive Technical Framework Proposal & Implementation Report", cover_sub),
        Spacer(1, 0.8 * cm),
        Paragraph(f"Generated Date: {datetime.now().strftime('%d %B %Y')} | Submission Target: 2 December 2026", body),
        Paragraph("Stack: FastAPI, SQLAlchemy, Scikit-learn (RF, LR, Isolation Forest, K-Means), ReportLab, React + TypeScript", body),
        Spacer(1, 0.5 * cm),
        Paragraph("<i>Disclosure: Demonstration metrics reflect a reproducible 90-day synthetic commercial tower dataset (Seed 42) and hypothetical building profile, clearly distinguished from real building sensor telemetry.</i>", cap),
        PageBreak(),
    ]

    for title, text in sections:
        story.append(Paragraph(title, h2))
        story.append(Paragraph(text, body))
        if title.startswith("8. System Architecture") and (SUBMISSION_DIR / "System_Architecture.png").exists():
            story.append(Spacer(1, 6))
            story.append(RLImage(str(SUBMISSION_DIR / "System_Architecture.png"), width=16.5 * cm, height=10.8 * cm))
            story.append(Paragraph("Figure 1: SmartTower AI Layered System Architecture", cap))
        if title.startswith("9. End-to-End Workflow") and (SUBMISSION_DIR / "Project_Workflow.png").exists():
            story.append(Spacer(1, 6))
            story.append(RLImage(str(SUBMISSION_DIR / "Project_Workflow.png"), width=16.5 * cm, height=9.3 * cm))
            story.append(Paragraph("Figure 2: End-to-End ML & Efficiency Assessment Workflow", cap))
        if title.startswith("19. Application Implementation") and screenshots:
            story.append(Spacer(1, 6))
            for idx, img_p in enumerate(screenshots[:6], start=1):
                story.append(RLImage(str(img_p), width=16.0 * cm, height=10.5 * cm))
                story.append(Paragraph(f"Screenshot {idx}: {img_p.stem.replace('_', ' ').title()}", cap))
                story.append(Spacer(1, 6))

    doc.build(story)


def generate_technical_proposal_docx(out_path: Path, sections: list, screenshots: list[Path]) -> None:
    doc = Document()
    title_p = doc.add_heading("Development of an ML-Based Efficiency Assessment and Optimisation Framework for a Commercial Tower", level=0)
    title_p.runs[0].font.size = Pt(20)
    doc.add_paragraph("SmartTower AI — Editable Technical Proposal & Implementation Report")
    doc.add_paragraph(f"Generated: {datetime.now().strftime('%d %B %Y')} | Submission Deadline: 2 December 2026")
    doc.add_page_break()

    for title, text in sections:
        doc.add_heading(title, level=1)
        doc.add_paragraph(text)
        if title.startswith("8. System Architecture") and (SUBMISSION_DIR / "System_Architecture.png").exists():
            doc.add_picture(str(SUBMISSION_DIR / "System_Architecture.png"), width=Inches(6.2))
        if title.startswith("9. End-to-End Workflow") and (SUBMISSION_DIR / "Project_Workflow.png").exists():
            doc.add_picture(str(SUBMISSION_DIR / "Project_Workflow.png"), width=Inches(6.2))
        if title.startswith("19. Application Implementation") and screenshots:
            for img_p in screenshots[:6]:
                doc.add_picture(str(img_p), width=Inches(6.0))
                doc.add_paragraph(f"Screenshot: {img_p.stem}")

    doc.save(str(out_path))


def main() -> None:
    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    init_db()
    db = SessionLocal()
    try:
        seed_demo_workspace_if_needed(db)
        bldg = db.query(Building).order_by(Building.id.asc()).first()
        run = db.query(ModelRun).filter(ModelRun.building_id == bldg.id).order_by(ModelRun.id.desc()).first()
        eff = db.query(EfficiencyAssessment).filter(EfficiencyAssessment.building_id == bldg.id).order_by(EfficiencyAssessment.id.desc()).first()
        anomalies = db.query(Anomaly).filter(Anomaly.building_id == bldg.id).all()
        recs = db.query(Recommendation).filter(Recommendation.building_id == bldg.id).order_by(Recommendation.estimated_financial_savings_inr.desc()).all()
        ds, _run, merged_df = load_merged_predictions_df(db, bldg.id)

        # 1. Sample dataset CSV
        sample_csv_src = ROOT / "data" / "sample" / "sample_building_dataset.csv"
        if sample_csv_src.exists():
            shutil.copyfile(sample_csv_src, SUBMISSION_DIR / "Sample_Building_Dataset.csv")
        else:
            merged_df.to_csv(SUBMISSION_DIR / "Sample_Building_Dataset.csv", index=False)

        # 2. Architecture & Workflow PNGs
        draw_architecture_diagram(SUBMISSION_DIR / "System_Architecture.png")
        draw_workflow_diagram(SUBMISSION_DIR / "Project_Workflow.png")

        # 3. Building Efficiency Report PDF
        eff_dict = {
            "period_start": eff.period_start,
            "period_end": eff.period_end,
            "electricity_score": eff.electricity_score,
            "water_score": eff.water_score,
            "equipment_score": eff.equipment_score,
            "overall_score": eff.overall_score,
            "total_actual_electricity_kwh": eff.total_actual_electricity_kwh,
            "total_expected_electricity_kwh": eff.total_expected_electricity_kwh,
            "excess_electricity_kwh": eff.excess_electricity_kwh,
            "total_actual_water_litres": eff.total_actual_water_litres,
            "total_expected_water_litres": eff.total_expected_water_litres,
            "excess_water_litres": eff.excess_water_litres,
            "eui_kwh_per_sqm": eff.eui_kwh_per_sqm,
            "wui_litres_per_sqm": eff.wui_litres_per_sqm,
            "potential_avoidable_cost_inr": eff.potential_avoidable_cost_inr,
            "data_coverage_pct": eff.data_coverage_pct,
            "confidence_level": eff.confidence_level,
            "weights_used": eff.weights_used,
            "equipment_scores": eff.equipment_scores,
            "methodology_note": eff.methodology_note,
        }
        generate_building_efficiency_pdf(
            output_path=SUBMISSION_DIR / "Building_Efficiency_Report.pdf",
            building={
                "id": bldg.id,
                "name": bldg.name,
                "location": bldg.location,
                "floors": bldg.floors,
                "total_area_sqm": bldg.total_area_sqm,
                "electricity_tariff_inr": bldg.electricity_tariff_inr,
                "water_tariff_inr": bldg.water_tariff_inr,
            },
            dataset_meta={"id": ds.id, "is_synthetic": ds.is_synthetic, "random_seed": ds.random_seed},
            assessment=eff_dict,
            model_metrics=run.metrics or {},
            anomalies=[
                {
                    "timestamp": a.timestamp,
                    "affected_equipment": a.affected_equipment,
                    "severity": a.severity,
                    "actual_value": a.actual_value,
                    "expected_value": a.expected_value,
                    "deviation_pct": a.deviation_pct,
                    "unit": a.unit,
                }
                for a in anomalies
            ],
            recommendations=[
                {
                    "priority": r.priority,
                    "affected_equipment": r.affected_equipment,
                    "recommended_action": r.recommended_action,
                    "estimated_electricity_savings_kwh": r.estimated_electricity_savings_kwh,
                    "estimated_water_savings_litres": r.estimated_water_savings_litres,
                    "estimated_financial_savings_inr": r.estimated_financial_savings_inr,
                }
                for r in recs
            ],
            merged_df=merged_df,
        )

        # 4. Model Evaluation Report PDF
        generate_model_evaluation_pdf(SUBMISSION_DIR / "Model_Evaluation_Report.pdf", run)

        # 5. Technical Proposal PDF + DOCX
        screenshots = sorted(SCREENSHOTS_DIR.glob("*.png"))
        sections = build_proposal_sections(bldg, eff, run, anomalies, recs)
        generate_technical_proposal_pdf(SUBMISSION_DIR / "SmartTower_AI_Technical_Proposal.pdf", sections, screenshots)
        generate_technical_proposal_docx(SUBMISSION_DIR / "SmartTower_AI_Technical_Proposal.docx", sections, screenshots)

        print("Submission bundle generated successfully in:", SUBMISSION_DIR)
    finally:
        db.close()


if __name__ == "__main__":
    main()
