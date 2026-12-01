# Project SPECTAR — Unit Standardisation and Conversion Report
**Document ID:** `SPEC-DOC-034`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Standardisation Specification & Registry  
**Revision:** `1.0.0`  
**Author:** Aerospace Thermodynamics & Instrumentation Specialist  
**Date:** `2026-11-16`  
**Status:** `CERTIFIED`

---

## 1. Executive Summary

Aviation systems, engine test cells, and automotive testbeds employ divergent, non-standard unit conventions: temperatures are recorded in Fahrenheit (°F), Rankine (°R), Kelvin (K), or Celsius (°C); pressures span PSI, psia, bar, Pa, kPa, MPa, or raw transducer millivolts; rotational speeds vary between rad/s and RPM; and fuel flow is documented in gallons per hour (GPH), $m^3/h$, or liters per hour (L/h).

Allowing unstandardized physical quantities into a shared digital twin or neural network leads to dimensional collapse, catastrophic scale imbalances, and uninterpretable physics loss terms.

Project SPECTAR enforces a strict **Aerospace Standard Unit Policy**:
- **Rotational Velocity:** Revolutions per Minute (`RPM`)
- **Temperature:** Degrees Celsius (`°C`)
- **Pressure:** Bar (`bar`, $1\,\text{bar} = 10^5\,\text{Pa} \approx 14.5038\,\text{PSI}$)
- **Volumetric Fuel Flow:** Liters per Hour (`L/h`)
- **Acceleration / Vibration:** Gravitational units ($g$, $1\,g = 9.80665\,\text{m/s}^2$)
- **Airspeed:** Meters per Second (`m/s`)
- **Altitude:** Meters (`m`)

---

## 2. Mathematical Conversion Formulations

All conversions in `ml/preprocessing/unit_conversion.py` implement exact, IEEE-754 double-precision formulas:

| Physical Dimension | Source Unit | Target Unit | Mathematical Conversion Formula | Scale / Offset Constants |
|---|---|---|---|---|
| Temperature | Fahrenheit (°F) | Celsius (°C) | $T_C = (T_F - 32.0) \times \frac{5}{9}$ | Offset: 32.0, Factor: 5/9 |
| Temperature | Kelvin (K) | Celsius (°C) | $T_C = T_K - 273.15$ | Offset: 273.15 |
| Temperature | Rankine (°R) | Celsius (°C) | $T_C = (T_R - 491.67) \times \frac{5}{9}$ | Offset: 491.67, Factor: 5/9 |
| Pressure | Pound-force/sq. in (PSI) | Bar (bar) | $P_{bar} = P_{PSI} \times 0.0689475729$ | Factor: 0.0689475729 |
| Pressure | Pascals (Pa) | Bar (bar) | $P_{bar} = \frac{P_{Pa}}{100,000.0}$ | Factor: 1e-5 |
| Pressure | Megapascals (MPa) | Bar (bar) | $P_{bar} = P_{MPa} \times 10.0$ | Factor: 10.0 |
| Pressure | Absolute PSI (psia) | Bar (bar) | $P_{bar} = P_{psia} \times 0.0689475729$ | Factor: 0.0689475729 |
| Rotational Speed | Radians per sec (rad/s) | RPM | $N_{RPM} = \omega \times \frac{60.0}{2\pi}$ | Factor: 9.5492965855 |
| Fuel Flow | Gallons per hour (GPH) | Liters per hour (L/h) | $\dot{V}_{L/h} = \dot{V}_{GPH} \times 3.785411784$ | Factor: 3.785411784 |
| Fuel Flow | Cubic meters/hr ($m^3/h$) | Liters per hour (L/h) | $\dot{V}_{L/h} = \dot{V}_{m^3/h} \times 1000.0$ | Factor: 1000.0 |
| Throttle Position | Volts (0 - 5V) | Percent (%) | $\text{TPS}_{\%} = \frac{V_{TPS} - 0.5}{4.0} \times 100.0$ | Offset: 0.5V, Span: 4.0V |
| Manifold Pressure | Volts (0 - 5V) | Kilopascals (kPa) | $\text{MAP}_{kPa} = \frac{V_{MAP} - 0.4}{4.0} \times 100.0 + 20.0$ | Automotive GM MAP transfer |

---

## 3. Dataset-by-Dataset Conversion Audit

### 3.1. NGAFID Fleet Telemetry (`ngafid_fleet`)
- `E1 CHT1..4` (°F) -> `cht_1..4_c` (°C). Observed range: 75 °F (23.9 °C) to 420 °F (215.6 °C).
- `E1 EGT1..4` (°F) -> `egt_1..4_c` (°C). Observed range: 600 °F (315.6 °C) to 1550 °F (843.3 °C).
- `E1 OilP` (PSI) -> `oil_pressure_bar` (bar). Observed range: 0 to 95 PSI (0 to 6.55 bar).
- `E1 OilT` (°F) -> `oil_temperature_c` (°C). Observed range: 80 °F (26.7 °C) to 220 °F (104.4 °C).
- `E1 FFlow` (GPH) -> `fuel_flow_lph` (L/h). Observed range: 0 to 18 GPH (0 to 68.1 L/h).

### 3.2. LiU-ICE Benchmark (`liu_ice`)
- `w_ice` (rad/s) -> `engine_rpm` (RPM). Observed range: 80 rad/s (763.9 RPM) to 630 rad/s (6016 RPM).
- `p_im`, `p_em`, `p_ic` (Pa) -> `_bar` (bar). Observed range: 35,000 Pa (0.35 bar) to 280,000 Pa (2.80 bar).
- `T_im` (K) -> `manifold_temp_c` (°C). Observed range: 295 K (21.85 °C) to 345 K (71.85 °C).

### 3.3. Marine Engine Benchmark (`marine_engine`)
- `Max. In-Cylinder Press. No.1..3` (MPa) -> `cyl_1..3_pmax_bar` (bar). Observed range: 4.5 MPa (45 bar) to 14.2 MPa (142 bar).

### 3.4. NASA C-MAPSS Benchmark (`nasa_cmapss`)
- Total temperature channels `s2` (T24), `s3` (T30), `s4` (T50) converted from Rankine (°R) to Celsius (°C).
- Combustor outlet pressure `s7` (P30) converted from psia to bar.

---

## 4. Preservation of Raw Provenance

In strict compliance with traceability standards:
- Converted columns are appended with standardized suffixes (`_c`, `_bar`, `_rpm`, `_lph`, `_g`).
- Original uncalibrated/unscaled raw telemetry channels are maintained unchanged in intermediate Parquet files.
- The complete conversion audit trail is exported to `data/manifests/unit_conversion_registry.csv`.
