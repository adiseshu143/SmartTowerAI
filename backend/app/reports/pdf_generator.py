"""PDF report generation using ReportLab and Matplotlib."""
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
GREEN = colors.HexColor("#059669")
SLATE = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")


def _draw_page_chrome(canvas, doc):
    """Draw subtle header rule and page number footer on every PDF page."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(1.8 * cm, 1.15 * cm, "SmartTower AI  |  Commercial Building Intelligence Platform")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.15 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.setLineWidth(0.5)
    canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
    canvas.restoreState()


def _build_charts(
    merged_df: pd.DataFrame,
    assessment: Dict[str, Any],
    chart_dir: Path,
    prefix: str,
) -> Dict[str, Path]:
    """Render clean Matplotlib charts for embedding in the PDF report."""
    chart_dir.mkdir(parents=True, exist_ok=True)
    df = merged_df.copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date
    daily = df.groupby("date", as_index=False).agg(
        actual_elec=("electricity_kwh", "sum"),
        expected_elec=("expected_electricity_kwh", "sum"),
        actual_water=("water_litres", "sum"),
        expected_water=("expected_water_litres", "sum"),
    )

    # Chart 1: Daily Actual vs Expected Electricity
    elec_chart = chart_dir / f"{prefix}_elec.png"
    fig, ax = plt.subplots(figsize=(7.2, 2.8), dpi=160)
    ax.plot(daily["date"], daily["actual_elec"], label="Actual (kWh)", color="#2563EB", linewidth=1.8)
    ax.plot(daily["date"], daily["expected_elec"], label="Expected Baseline (kWh)", color="#10B981", linestyle="--", linewidth=1.6)
    ax.set_title("Daily Electricity Consumption: Actual vs ML Expected", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_ylabel("kWh / day", fontsize=8)
    ax.tick_params(axis="x", labelsize=7, rotation=25)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(elec_chart)
    plt.close(fig)

    # Chart 2: Equipment Efficiency Scores
    equip_chart = chart_dir / f"{prefix}_equip.png"
    eq_scores = assessment.get("equipment_scores", {})
    labels = [v["label"] for v in eq_scores.values()]
    scores = [v["score"] for v in eq_scores.values()]
    fig, ax = plt.subplots(figsize=(7.2, 2.7), dpi=160)
    bar_colors = ["#10B981" if s >= 90 else ("#F59E0B" if s >= 75 else "#EF4444") for s in scores]
    bars = ax.barh(labels, scores, color=bar_colors, height=0.55)
    ax.set_xlim(0, 108)
    ax.set_title("Equipment Subsystem Operational Efficiency Indicator (0-100)", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_xlabel("Efficiency Indicator", fontsize=8)
    ax.tick_params(labelsize=8)
    ax.grid(axis="x", alpha=0.25)
    for bar, sc in zip(bars, scores):
        ax.text(sc + 1.2, bar.get_y() + bar.get_height() / 2, f"{sc:.1f}%", va="center", fontsize=8)
    plt.tight_layout()
    fig.savefig(equip_chart)
    plt.close(fig)

    # Chart 3: Daily Water Actual vs Expected
    water_chart = chart_dir / f"{prefix}_water.png"
    fig, ax = plt.subplots(figsize=(7.2, 2.6), dpi=160)
    ax.plot(daily["date"], daily["actual_water"], label="Actual (L)", color="#06B6D4", linewidth=1.8)
    ax.plot(daily["date"], daily["expected_water"], label="Expected Baseline (L)", color="#0F172A", linestyle="--", linewidth=1.5)
    ax.set_title("Daily Water Consumption: Actual vs ML Expected", fontsize=10, fontweight="bold", color="#0F172A")
    ax.set_ylabel("Litres / day", fontsize=8)
    ax.tick_params(axis="x", labelsize=7, rotation=25)
    ax.tick_params(axis="y", labelsize=8)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(water_chart)
    plt.close(fig)

    return {"elec": elec_chart, "equip": equip_chart, "water": water_chart}


def generate_building_efficiency_pdf(
    output_path: Path,
    building: Dict[str, Any],
    dataset_meta: Dict[str, Any],
    assessment: Dict[str, Any],
    model_metrics: Dict[str, Any],
    anomalies: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    merged_df: pd.DataFrame,
) -> Path:
    """Create a comprehensive downloadable Building Efficiency Assessment PDF report."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    charts = _build_charts(merged_df, assessment, output_path.parent / "_charts", output_path.stem)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"SmartTower AI Efficiency Report - {building['name']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("STTitle", parent=styles["Heading1"], fontSize=20, textColor=NAVY, spaceAfter=6)
    h2_style = ParagraphStyle("STH2", parent=styles["Heading2"], fontSize=13, textColor=BLUE, spaceBefore=10, spaceAfter=5)
    body_style = ParagraphStyle("STBody", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1E293B"))
    note_style = ParagraphStyle("STNote", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=SLATE)

    story = []

    # Header / Overview
    story.append(Paragraph("SmartTower AI — Commercial Building Efficiency Assessment Report", title_style))
    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Building: <b>{building['name']}</b> ({building['location']})",
            note_style,
        )
    )
    if dataset_meta.get("is_synthetic"):
        story.append(
            Paragraph(
                f"<b>Data Source:</b> Simulation Dataset (Seed {dataset_meta.get('random_seed', 42)}) — "
                "reproducible operational simulation telemetry. Not live physical meter feed.",
                note_style,
            )
        )
    else:
        story.append(
            Paragraph(
                "<b>Data Source:</b> Imported Historical Building Consumption Records.",
                note_style,
            )
        )
    story.append(Spacer(1, 10))

    # Executive Summary Table
    story.append(Paragraph("1. Executive Summary & Building Overview", h2_style))
    p_start = str(assessment["period_start"])[:16]
    p_end = str(assessment["period_end"])[:16]
    story.append(
        Paragraph(
            f"Assessment Period: <b>{p_start}</b> to <b>{p_end}</b> | Data Coverage: <b>{assessment['data_coverage_pct']}%</b> "
            f"(Confidence: {assessment['confidence_level'].upper()}). "
            f"The proposed overall operational efficiency indicator is <b>{assessment['overall_score']}/100</b>, "
            f"with an estimated avoidable operating cost of <b>INR {assessment['potential_avoidable_cost_inr']:,.2f}</b> "
            f"from {assessment['excess_electricity_kwh']:,.1f} kWh excess electricity and "
            f"{assessment['excess_water_litres']:,.0f} L excess water.",
            body_style,
        )
    )
    story.append(Spacer(1, 6))

    kpi_data = [
        ["Indicator", "Value", "Benchmark / Context"],
        ["Overall Efficiency Score", f"{assessment['overall_score']} / 100", "Weights: 50% Elec / 25% Water / 25% Equip"],
        ["Electricity Efficiency", f"{assessment['electricity_score']} / 100", f"Actual: {assessment['total_actual_electricity_kwh']:,.1f} kWh vs Exp: {assessment['total_expected_electricity_kwh']:,.1f} kWh"],
        ["Water Efficiency", f"{assessment['water_score']} / 100", f"Actual: {assessment['total_actual_water_litres']:,.0f} L vs Exp: {assessment['total_expected_water_litres']:,.0f} L"],
        ["Equipment Efficiency (Diagnostic)", f"{assessment['equipment_score']} / 100", "Average across 6 monitored subsystems"],
        ["Energy Use Intensity (EUI)", f"{assessment['eui_kwh_per_sqm']} kWh/m2", f"Floor Area: {building['total_area_sqm']:,.0f} m2 ({building['floors']} floors)"],
        ["Water Use Intensity (WUI)", f"{assessment['wui_litres_per_sqm']} L/m2", f"Tariffs: INR {building['electricity_tariff_inr']}/kWh, INR {building['water_tariff_inr']}/L"],
        ["Potential Avoidable Cost", f"INR {assessment['potential_avoidable_cost_inr']:,.2f}", "100% of detected excess (see Scenarios below)"],
    ]
    kpi_table = Table(kpi_data, colWidths=[5.2 * cm, 3.8 * cm, 8.2 * cm])
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 8))

    # Resource & Equipment Charts
    story.append(Paragraph("2. Resource Consumption & Equipment Performance Analysis", h2_style))
    story.append(Image(str(charts["elec"]), width=16.8 * cm, height=6.5 * cm))
    story.append(Spacer(1, 6))
    story.append(Image(str(charts["water"]), width=16.8 * cm, height=6.0 * cm))
    story.append(Spacer(1, 6))
    story.append(Image(str(charts["equip"]), width=16.8 * cm, height=6.2 * cm))
    story.append(PageBreak())

    # ML Evaluation Metrics
    story.append(Paragraph("3. Machine Learning Model Evaluation Metrics", h2_style))
    elec_rf = model_metrics.get("electricity", {}).get("random_forest_test_normal", {})
    elec_lr = model_metrics.get("electricity", {}).get("linear_regression_test_normal", {})
    water_rf = model_metrics.get("water", {}).get("random_forest_test_normal", {})
    anom_overall = (model_metrics.get("anomaly_detection", {}) or {}).get("overall") or {}

    ml_rows = [
        ["Model / Task", "MAE", "RMSE", "R2 / F1", "Notes"],
        ["Electricity - Random Forest (Primary)", str(elec_rf.get("mae", "-")), str(elec_rf.get("rmse", "-")), f"R2={elec_rf.get('r2', '-')}", "Chronological test split (normal periods)"],
        ["Electricity - Linear Regression (Baseline)", str(elec_lr.get("mae", "-")), str(elec_lr.get("rmse", "-")), f"R2={elec_lr.get('r2', '-')}", "Comparison linear baseline"],
        ["Water - Random Forest (Primary)", str(water_rf.get("mae", "-")), str(water_rf.get("rmse", "-")), f"R2={water_rf.get('r2', '-')}", "Litres/hour baseline model"],
    ]
    if anom_overall:
        ml_rows.append(
            [
                "Isolation Forest + Residual Detector",
                f"Prec={anom_overall.get('precision', '-')}",
                f"Rec={anom_overall.get('recall', '-')}",
                f"F1={anom_overall.get('f1', '-')}",
                f"TP={anom_overall.get('true_positives', 0)}, FP={anom_overall.get('false_positives', 0)}, FN={anom_overall.get('false_negatives', 0)}",
            ]
        )
    ml_table = Table(ml_rows, colWidths=[5.5 * cm, 2.2 * cm, 2.2 * cm, 2.3 * cm, 5.0 * cm])
    ml_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ml_table)
    story.append(Spacer(1, 10))

    # Detected Anomalies Summary
    story.append(Paragraph("4. Top Detected Consumption Anomalies (Requiring Inspection)", h2_style))
    anom_rows = [["Timestamp", "Affected System", "Severity", "Actual", "Expected", "Deviation"]]
    for a in sorted(anomalies, key=lambda x: x["deviation_pct"], reverse=True)[:10]:
        anom_rows.append(
            [
                str(a["timestamp"])[:16],
                a["affected_equipment"],
                a["severity"].upper(),
                f"{a['actual_value']:.1f} {a['unit']}",
                f"{a['expected_value']:.1f} {a['unit']}",
                f"+{a['deviation_pct']:.1f}%",
            ]
        )
    if len(anom_rows) == 1:
        anom_rows.append(["None detected", "-", "-", "-", "-", "-"])
    anom_table = Table(anom_rows, colWidths=[3.3 * cm, 3.6 * cm, 2.2 * cm, 2.7 * cm, 2.7 * cm, 2.7 * cm])
    anom_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(anom_table)
    story.append(Spacer(1, 10))

    # Optimisation Recommendations
    story.append(Paragraph("5. Prioritised Optimisation Recommendations & Estimated Savings", h2_style))
    rec_rows = [["Priority", "Equipment", "Recommended Action", "Resource Savings", "Est. Savings (INR)"]]
    total_rec_inr = 0.0
    for r in recommendations:
        res_str = []
        if r["estimated_electricity_savings_kwh"] > 0:
            res_str.append(f"{r['estimated_electricity_savings_kwh']:,.0f} kWh")
        if r["estimated_water_savings_litres"] > 0:
            res_str.append(f"{r['estimated_water_savings_litres']:,.0f} L")
        total_rec_inr += r["estimated_financial_savings_inr"]
        rec_rows.append(
            [
                r["priority"].upper(),
                r["affected_equipment"],
                Paragraph(r["recommended_action"], note_style),
                ", ".join(res_str) or "-",
                f"INR {r['estimated_financial_savings_inr']:,.0f}",
            ]
        )
    rec_rows.append(["TOTAL", "-", "Combined medium-scenario recoverable estimate (no double counting)", "-", f"INR {total_rec_inr:,.0f}"])
    rec_table = Table(rec_rows, colWidths=[1.8 * cm, 2.8 * cm, 6.8 * cm, 2.8 * cm, 3.0 * cm])
    rec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), GREEN),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), BG_LIGHT),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(rec_table)
    story.append(Spacer(1, 10))

    # Assumptions, Limitations, Conclusion
    story.append(Paragraph("6. Assumptions, Limitations & Conclusion", h2_style))
    story.append(Paragraph(assessment["methodology_note"], body_style))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "All operational recommendations require review and approval by qualified building facility engineers before altering "
            "BMS schedules or equipment setpoints. Detected anomalies indicate statistical deviations from expected baselines rather "
            "than confirmed mechanical failures. Implementing the prioritised actions above is estimated to recover up to "
            f"<b>INR {total_rec_inr:,.0f}</b> over a comparable operating window without compromising occupant comfort or IAQ.",
            body_style,
        )
    )

    doc.build(story, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)
    return output_path
