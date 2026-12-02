# SmartTower AI — Efficiency Assessment Methodology

## Resource Efficiency Formula
For any resource or equipment subsystem over a selected assessment period:
$$\text{Resource Efficiency} = \min\left(100,\; \frac{\sum \text{Expected Consumption}}{\sum \text{Actual Consumption}} \times 100\right)$$

## Edge-Case & Integrity Guards
- **Zero-Actual Guard**: If expected consumption $> 0$ while actual consumption $= 0$, the engine flags `verify_meter_or_outage` and assigns `0.0` rather than falsely awarding 100% efficiency.
- **Comfort & Safety Guard**: Reduced consumption is never rewarded at the expense of required ventilation, indoor air quality, or occupant safety.
- **Certification Disclaimer**: The score is explicitly labelled as a **proposed baseline-relative operational efficiency indicator**, not an official green-building certification (LEED, IGBC, or BEE Star Rating).

## Overall Building Score & Weighting
$$\text{Overall Efficiency} = (0.50 \times \text{Electricity}) + (0.25 \times \text{Water}) + (0.25 \times \text{Equipment})$$
Weights are user-configurable in Settings and strictly validated to sum to `1.0` (100%). Because the Equipment Efficiency dimension (average across 6 electrical subsystems) overlaps with Total Electricity, it serves as a diagnostic performance breakdown, while **Potential Avoidable Cost** is computed strictly from Total Electricity Excess + Total Water Excess to eliminate double counting.
