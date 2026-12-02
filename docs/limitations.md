# SmartTower AI — Limitations & Assumptions

## Demonstration Assumptions
- Default building parameters (`SmartTower Commercial Complex`, Hyderabad, 20 floors, 25,000 m², 1,500 max occupancy, 8 AM–8 PM operating hours, ₹8/kWh electricity tariff, ₹0.08/L water tariff) are **hypothetical demonstration assumptions** and are fully user-configurable.
- The included 90-day hourly dataset (`2,160` records, seed `42`) is **synthetically generated** and never presented as real physical meter telemetry.

## Methodological & Technical Limitations
1. **Baseline-Relative Indicator**: The efficiency score (`0–100`) measures operational performance relative to an ML-predicted baseline for the building's own historical normal operation. It is **not** an official certification such as LEED, IGBC, or BEE Star Rating.
2. **Diagnostic Overlap**: The Equipment Efficiency component (25% default weight) overlaps with Total Electricity consumption and is included purely as a diagnostic breakdown; avoidable cost calculations use aggregate electricity and water excess to prevent double counting.
3. **Inspection vs Fault Proof**: Isolation Forest + residual anomalies flag statistical deviations that require facility engineer verification; they do not definitively prove mechanical failure or water pipe leakage.
4. **Estimated vs Verified Savings**: Projected financial savings depend on assumed recoverable fractions (45%/65%/85%) and static tariffs; verified savings require post-implementation Measurement & Verification (M&V).
5. **No Physical Actuation**: SmartTower AI is an advisory decision-support system and never sends automated control signals to physical chillers, pumps, or lighting panels.
6. **Single-Tenant Local Auth**: Optional `users` schema and PBKDF2 password hashing are provided in the database/security layer; interactive login gating is deferred to Priority 2 multi-user deployment.
