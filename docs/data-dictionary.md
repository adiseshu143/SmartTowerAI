# SmartTower AI — Data Dictionary

| Field Name | Type | Unit | Description | Validation / Constraint |
|---|---|---|---|---|
| `timestamp` | DateTime | ISO-8601 | Hourly measurement timestamp | Required, valid datetime, sorted chronologically, deduplicated |
| `building_id` | Integer | ID | Reference to `buildings.id` | Foreign key |
| `occupancy` | Integer | People | Estimated tower occupant count during hour | `>= 0` |
| `outdoor_temperature_c` | Float | °C | Ambient outside dry-bulb temperature | Numeric |
| `indoor_temperature_c` | Float | °C | Average indoor zone temperature | Numeric |
| `humidity_percent` | Float | % RH | Relative humidity | Clipped to `0–100` |
| `electricity_kwh` | Float | kWh | Total building electricity consumption | `>= 0`, reconciled to sum of 6 subsystems |
| `water_litres` | Float | Litres | Total building water consumption | `>= 0` |
| `hvac_kwh` | Float | kWh | Chiller, AHU, and cooling tower electricity | `>= 0` |
| `lighting_kwh` | Float | kWh | Floor and common-area lighting electricity | `>= 0` |
| `elevator_kwh` | Float | kWh | Passenger and service lift electricity | `>= 0` |
| `pump_kwh` | Float | kWh | Domestic & HVAC booster pump electricity | `>= 0` |
| `ventilation_kwh` | Float | kWh | Fresh air & exhaust fan electricity | `>= 0` |
| `other_equipment_kwh` | Float | kWh | UPS, IT closets, and plug loads | `>= 0` |
| `equipment_operating_hours` | Float | Hours | Active operating fraction within the hour | `0.0–24.0` (typically `0.0–1.0` hourly) |
| `is_anomaly_gt` | Boolean | Flag | Synthetic dataset ground-truth anomaly flag (evaluation only) | Never fed into ML inference features |
| `anomaly_type_gt` | String | Label | Synthetic injected fault scenario label (evaluation only) | Never fed into ML inference features |
