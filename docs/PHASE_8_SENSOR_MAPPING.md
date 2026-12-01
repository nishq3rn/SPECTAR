# PROJECT SPECTAR — SPEC-DOC-103
## Sensor Mapping, Alias Resolution and Range Validation Specification
**Document ID:** SPEC-DOC-103  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Sensor Registry & Normalization Specifications  
**Author:** Aero-Piston Engine Systems Analyst & Data-Quality Specialist

---

### 1. Executive Summary

Aero-piston engine telemetry originates from heterogeneous avionics buses, data-acquisition units (DAQs), FADEC ECUs, and simulation models. Different systems frequently use disparate variable identifiers, abbreviations, or legacy names for identical physical variables (e.g., `rpm`, `engine_rpm`, `n_crank` versus `engine_speed_rpm`).

`SPEC-DOC-103` defines:
- The canonical aero-piston sensor registry ([configs/sensor_registry.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/sensor_registry.yaml)).
- The alias resolution logic implemented in [telemetry/ingestion/sensor_mapper.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/sensor_mapper.py).
- Certified physical plausibility limits based on the Austro Engine E4P / AE330 type certificate (EASA.E.200).

---

### 2. Canonical Sensor Registry & Plausibility Limits

The 12 canonical sensor channels, their official SI/aviation units, and their certified Austro AE330 boundaries are defined below:

| Canonical Channel Name | Standard Unit | Aliases | Min Plausible | Max Plausible | Max Rate of Change (/s) | Certified Operating Limit |
| :--- | :---: | :--- | :---: | :---: | :---: | :--- |
| `engine_speed_rpm` | `rpm` | `rpm`, `engine_rpm`, `crank_speed` | 0.0 | 3500.0 | 2500.0 | 3880 RPM (Max Take-off, 5 min) |
| `manifold_pressure_bar` | `bar` | `map`, `map_bar`, `manifold_pressure` | 0.20 | 3.50 | 5.0 | 2.50 bar (Full Boost) |
| `fuel_flow_lph` | `lph` | `ff`, `fuel_flow`, `fuel_rate_lph` | 0.0 | 60.0 | 25.0 | 48.0 L/h (Max Power) |
| `coolant_temperature_c`| `celsius`| `coolant_temp`, `clt`, `t_coolant` | -40.0 | 125.0 | 10.0 | 103.0 °C (EASA Max Continuous) |
| `oil_temperature_c` | `celsius`| `oil_temp`, `t_oil`, `engine_oil_temp` | -40.0 | 145.0 | 5.0 | 135.0 °C (EASA Max Limit) |
| `cylinder_head_temperature_c`| `celsius`| `cht`, `t_cht`, `cylinder_head_temp` | -40.0 | 260.0 | 15.0 | 250.0 °C (Thermal Redline) |
| `exhaust_gas_temperature_c` | `celsius`| `egt`, `t_egt`, `exhaust_temp` | -40.0 | 950.0 | 100.0 | 850.0 °C (Turbine Inlet Bound) |
| `oil_pressure_bar` | `bar` | `oil_press`, `p_oil`, `oil_pressure` | 0.0 | 10.0 | 8.0 | 2.5 – 6.5 bar (Normal Range) |
| `throttle_pct` | `pct` | `throttle`, `tps`, `power_lever_pct` | 0.0 | 100.0 | 200.0 | 0 – 100 % |
| `ambient_pressure_bar` | `bar` | `p_amb`, `baro_pressure`, `static_p` | 0.20 | 1.10 | 0.5 | 0.30 – 1.05 bar (0 to 30,000 ft) |
| `ambient_temperature_c`| `celsius`| `t_amb`, `oat`, `outside_air_temp` | -60.0 | 60.0 | 2.0 | -55 to +50 °C |
| `indicated_airspeed_mps`| `mps` | `ias`, `v_ias`, `airspeed_mps` | 0.0 | 120.0 | 30.0 | 0 to 90 m/s (UAV envelope) |

---

### 3. Alias Resolution Mechanism

The sensor mapper parses incoming keys case-insensitively and removes extraneous underscores:
```python
def resolve_channel(self, raw_name: str) -> str:
    cleaned = raw_name.strip().lower()
    return self.alias_map.get(cleaned, cleaned)
```
If an alias is recognized, it is immediately remapped to the canonical identifier. If a channel is unrecognized, its original key is preserved in the payload to ensure non-destructive ingestion.

---

### 4. Plausibility Range Audit & Event Emission

When a channel's value breaches its physical limits:
1. The channel is flagged as `OUT_OF_BOUNDS` in the `ChannelQualityReport`.
2. A structured telemetry event is emitted:
   - `event_type = EventType.SENSOR_OUT_OF_BOUNDS`
   - `severity = EventSeverity.WARNING`
3. The measurement is excluded from the direct twin observer state update to prevent model divergence, while remaining logged in the raw observation table for auditability.
