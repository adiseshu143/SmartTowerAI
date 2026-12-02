# SmartTower AI — Optimisation Recommendation Engine & Savings

## Evidence-Based Rules
Recommendations are generated directly from observed residuals (`Actual - Expected`) and Isolation Forest anomalies:
1. **HVAC System**: Flags excess HVAC load during non-working or low-occupancy hours (`<25%` occupancy); recommends BMS schedule review, setpoint deadband tuning within comfort limits, and coil/filter inspection.
2. **Lighting System**: Flags elevated lighting kWh outside operating hours; recommends occupancy/daylight sensor sweeps and override audits.
3. **Water System**: Flags persistent overnight excess flow; recommends inspecting riser isolation valves, restroom fixtures, and tank float valves for potential leakage.
4. **Water Pumps**: Flags excess pump energy; recommends inspecting strainers, discharge pressure setpoints, check valves, and VFD staging.
5. **Elevators**: Flags consumption above occupancy-adjusted baseline; recommends standby sleep-mode checks and group dispatch tuning.
6. **Ventilation**: Flags excess fan energy under comparable occupancy/humidity; recommends CO2-based demand-controlled ventilation audits maintaining IAQ standards.

## Savings Calculation & No Double Counting
$$\text{Estimated Recoverable Savings} = \text{Detected Excess} \times \text{Recoverable Fraction} \times \text{Tariff}$$
- Supports **Low (45%)**, **Medium (65%)**, **High (85%)**, and custom recoverable fractions.
- Subsystem electricity savings are proportionally capped so their sum never exceeds the building's aggregate excess electricity recovery cap.
- All savings are clearly labelled as **estimated** recoverable savings, distinct from verified post-retrofit meter savings.
