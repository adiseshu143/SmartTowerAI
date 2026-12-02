"""In-memory vector PDF report generation using ReportLab (serverless-safe, zero Matplotlib)."""
from datetime import datetime
import io
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from reportlab.graphics.charts.barcharts import HorizontalBarChart, VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#2563EB")
CYAN = colors.HexColor("#0891B2")
GREEN = colors.HexColor("#059669")
AMBER = colors.HexColor("#D97706")
RED = colors.HexColor("#DC2626")
SLATE = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")


def _draw_page_chrome(canvas, doc):
    """Draw subtle footer rule and page number on every PDF page."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SLATE)
    canvas.drawString(1.8 * cm, 1.15 * cm, "SmartTower AI  |  Commercial Building Intelligence Platform")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.15 * cm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.setLineWidth(0.5)
    canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
    canvas.restoreState()


def _make_daily_bar_drawing(
    title: str,
    dates: List[str],
    actual_vals: List[float],
    expected_vals: List[float],
    actual_color,
    expected_color,
) -> Drawing:
    """Create a crisp ReportLab vector comparison bar chart (last 20 days for legibility)."""
    drawing = Drawing(475, 165)
    drawing.add(String(0, 152, title, fontName="Helvetica-Bold", fontSize=10, fillColor=NAVY))

    n = min(20, len(dates))
    d_slice = [d[5:] for d in dates[-n:]]
    a_slice = [round(v, 1) for v in actual_vals[-n:]]
    e_slice = [round(v, 1) for v in expected_vals[-n:]]

    chart = VerticalBarChart()
    chart.x = 38
    chart.y = 22
    chart.width = 425
    chart.height = 115
    chart.data = [a_slice or [0.0], e_slice or [0.0]]
    chart.groupSpacing = 6
    chart.barSpacing = 1
    chart.bars[0].fillColor = actual_color
    chart.bars[0].strokeColor = actual_color
    chart.bars[1].fillColor = expected_color
    chart.bars[1].strokeColor = expected_color
    chart.categoryAxis.categoryNames = d_slice or ["-"]
    chart.categoryAxis.labels.fontSize = 6.5
    chart.categoryAxis.labels.angle = 30
    chart.categoryAxis.labels.boxAnchor = "ne"
    chart.valueAxis.valueMin = 0
    chart.valueAxis.labels.fontSize = 7
    chart.valueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    chart.valueAxis.visibleGrid = True
    drawing.add(chart)
    return drawing


def _make_equipment_drawing(assessment: Dict[str, Any]) -> Drawing:
    """Create a crisp ReportLab horizontal bar chart of equipment subsystem efficiency scores."""
    drawing = Drawing(475, 165)
    drawing.add(
        String(0, 152, "Equipment Subsystem Operational Efficiency Indicator (0-100%)", fontName="Helvetica-Bold", fontSize=10, fillColor=NAVY)
    )
    eq_scores = assessment.get("equipment_scores", {})
    labels = [v["label"] for v in eq_scores.values()] or ["None"]
    scores = [round(float(v["score"]), 1) for v in eq_scores.values()] or [0.0]

    chart = HorizontalBarChart()
    chart.x = 115
    chart.y = 18
    chart.width = 345
    chart.height = 122
    chart.data = [scores]
    chart.bars[0].fillColor = GREEN
    chart.bars[0].strokeColor = GREEN
    chart.categoryAxis.categoryNames = labels
    chart.categoryAxis.labels.fontSize = 7.5
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = 105
    chart.valueAxis.labels.fontSize = 7.5
    chart.valueAxis.gridStrokeColor = colors.HexColor("#E2E8F0")
    chart.valueAxis.visibleGrid = True
    chart.barLabelFormat = "%.1f%%"
    chart.barLabels.nudge = 12
    chart.barLabels.fontSize = 7
    drawing.add(chart)
    return drawing


def generate_building_efficiency_pdf_bytes(
    building: Dict[str, Any],
    dataset_meta: Dict[str, Any],
    assessment: Dict[str, Any],
    model_metrics: Dict[str, Any],
    anomalies: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    merged_df: pd.DataFrame,
) -> bytes:
    """Build a downloadable Building Efficiency Assessment PDF purely in memory."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"SmartTower AI Efficiency Report - {building['name']}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("STTitle", parent=styles["Heading1"], fontSize=19, textColor=NAVY, spaceAfter=6)
    h2_style = ParagraphStyle("STH2", parent=styles["Heading2"], fontSize=12.5, textColor=BLUE, spaceBefore=10, spaceAfter=5)
    body_style = ParagraphStyle("STBody", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=colors.HexColor("#1E293B"))
    note_style = ParagraphStyle("STNote", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=SLATE)

    df = merged_df.copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d")
    daily = df.groupby("date", as_index=False).agg(
        actual_elec=("electricity_kwh", "sum"),
        expected_elec=("expected_electricity_kwh", "sum"),
        actual_water=("water_litres", "sum"),
        expected_water=("expected_water_litres", "sum"),
    )

    story = []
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
        story.append(Paragraph("<b>Data Source:</b> Imported Historical Building Consumption Records.", note_style))
    story.append(Spacer(1, 10))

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

    story.append(Paragraph("2. Resource Consumption & Equipment Performance Analysis", h2_style))
    story.append(
        _make_daily_bar_drawing(
            "Daily Electricity Consumption (kWh): Actual (Blue) vs Expected Baseline (Green)",
            daily["date"].tolist(),
            daily["actual_elec"].tolist(),
            daily["expected_elec"].tolist(),
            BLUE,
            GREEN,
        )
    )
    story.append(Spacer(1, 6))
    story.append(
        _make_daily_bar_drawing(
            "Daily Water Consumption (Litres): Actual (Cyan) vs Expected Baseline (Navy)",
            daily["date"].tolist(),
            daily["actual_water"].tolist(),
            daily["expected_water"].tolist(),
            CYAN,
            NAVY,
        )
    )
    story.append(Spacer(1, 6))
    story.append(_make_equipment_drawing(assessment))
    story.append(PageBreak())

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
    return buf.getvalue()


def generate_building_efficiency_pdf(
    output_path: Optional[Path],
    building: Dict[str, Any],
    dataset_meta: Dict[str, Any],
    assessment: Dict[str, Any],
    model_metrics: Dict[str, Any],
    anomalies: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    merged_df: pd.DataFrame,
) -> Path | bytes:
    """Generate PDF bytes and optionally write to disk (for local scripts/submission)."""
    pdf_bytes = generate_building_efficiency_pdf_bytes(
        building=building,
        dataset_meta=dataset_meta,
        assessment=assessment,
        model_metrics=model_metrics,
        anomalies=anomalies,
        recommendations=recommendations,
        merged_df=merged_df,
    )
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(pdf_bytes)
        return output_path
    return pdf_bytes
