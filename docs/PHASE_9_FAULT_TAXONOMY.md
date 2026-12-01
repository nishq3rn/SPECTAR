# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Verified Aero-Piston Fault Taxonomy & Failure Mechanism Directory
**Document ID:** `SPEC-DOC-122`  
**Classification:** Diagnostic Engineering & Propulsion Systems Specification  
**Subsystem:** Diagnostic Layer / Taxonomy (`diagnostics/taxonomy/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Scope & Taxonomy Design Principles

The Project SPECTAR Fault Taxonomy classifies observable engine anomalies into structured categories based on underlying physical damage, thermodynamic disruption, and operational criticality for MALE UAV operations.

The design adheres to four fundamental principles:
1. **Physical Traceability:** Every fault mode correlates with a known mechanical, thermal, fluid-dynamic, or electrical failure mechanism in certified aero-piston engines (e.g. EASA TCDS E.200).
2. **Multi-Channel Observability:** No fault mode is included unless its presence alters observable telemetry states or generates detectable observer residuals.
3. **Safety Criticality Grading:** Faults are categorized according to EASA CS-E / FAR-33 hazard severity definitions (`INFO`, `ADVISORY`, `CAUTION`, `WARNING`, `EMERGENCY`).
4. **Distinction from Sensor Degradation:** Transducer artifacts (stuck values, dropouts, calibration offsets) are partitioned into an explicit `INSTRUMENTATION` subsystem to prevent false engine teardown recommendations.

---

### 2. Subsystem Fault Directory

```
+----------------------------------------------------------------------------------------------------+
|                                    SPECTAR FAULT TAXONOMY HIERARCHY                                |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ 1. COOLING SUBSYSTEM ]                                                                          |
|  - FAULT_RAD_FOULING: External radiator core blockage, mud/insect accumulation, airflow deficit    |
|  - FAULT_COOLANT_LEAK: Hose rupture, seal blow-by, coolant boiling and fluid ejection               |
|                                                                                                    |
|  [ 2. LUBRICATION SUBSYSTEM ]                                                                      |
|  - FAULT_OIL_PRESS_LOSS: Pump mechanical failure, pressure relief valve stuck open, journal leak  |
|  - FAULT_OIL_OVERHEAT: Oil heat exchanger bypass failure, excessive engine friction heat          |
|                                                                                                    |
|  [ 3. INDUCTION & TURBOCHARGER SUBSYSTEM ]                                                         |
|  - FAULT_INTAKE_RESTRICTION: Air filter particulate saturation, induction icing                    |
|  - FAULT_TURBO_WASTEGATE: Wastegate actuator stiction, pneumatic diaphragm tear, overboost/lag     |
|                                                                                                    |
|  [ 4. COMMON-RAIL FUEL INJECTION SUBSYSTEM ]                                                       |
|  - FAULT_INJECTOR_COKING: Micro-orifice carbon deposits, spray pattern distortion, flow deficit    |
|  - FAULT_FUEL_PRESSURE_DROP: High-pressure rail pump wear, fuel line cavitation, filter clogging   |
|                                                                                                    |
|  [ 5. MECHANICAL & GOVERNOR SUBSYSTEM ]                                                            |
|  - FAULT_HIGH_VIBRATION: Rotating unbalance, blade damage, engine mount isolator deterioration    |
|  - FAULT_GOVERNOR_HUNTING: Hydraulic governor pilot valve cavitation, servo hunting (1-3 Hz)      |
|  - FAULT_CYLINDER_MISFIRE: Combustion drop on individual cylinder, valve seating failure          |
|                                                                                                    |
|  [ 6. INSTRUMENTATION & TELEMETRY SUBSYSTEM ]                                                      |
|  - FAULT_SENSOR_DRIFT: Thermocouple / strain gauge gradual calibration bias without plant change   |
|  - FAULT_SENSOR_DROPOUT_OR_STUCK: Open/short circuit, ADC freezing, telecommunication dropout      |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. Detailed Fault Mode Matrix

| Fault Code | Subsystem | Criticality | Detection Signatures | Action Required |
| :--- | :--- | :--- | :--- | :--- |
| `FAULT_RAD_FOULING` | COOLING | WARNING (3) | Coolant temp drift $> +8^\circ\text{C}$ residual, oil temp creep | Increase ram-air speed, reduce power |
| `FAULT_COOLANT_LEAK` | COOLING | CRITICAL (5) | Rapid coolant temp runaway $> +15^\circ\text{C}$, CHT surge | Precautionary descent, prepare forced landing |
| `FAULT_OIL_PRESS_LOSS` | LUBRICATION | EMERGENCY (5) | Oil press $< 1.50\,\text{bar}$, delivery index $< 2.0\,\text{bar/kRPM}$ | Reduce power immediately, execute forced landing |
| `FAULT_OIL_OVERHEAT` | LUBRICATION | WARNING (4) | Oil temp $> 135^\circ\text{C}$, oil press depression | Reduce climb angle, level off, divert |
| `FAULT_INTAKE_RESTRICTION`| INDUCTION | CAUTION (3) | Manifold pressure residual $\Delta P_{\text{map}} < -0.25\,\text{bar}$ | Engage alternate air door |
| `FAULT_TURBO_WASTEGATE` | INDUCTION | WARNING (4) | Manifold pressure overboost/underboost | Adjust throttle gently, maintain level flight |
| `FAULT_INJECTOR_COKING` | FUEL | WARNING (3) | Cylinder EGT dispersion $> 45^\circ\text{C}$, BSFC rise | Maintain continuous power, schedule inspection |
| `FAULT_FUEL_PRESSURE_DROP`| FUEL | CRITICAL (5) | Uncommanded fuel flow deficit, speed sag | Turn auxiliary electric fuel pump ON, divert |
| `FAULT_HIGH_VIBRATION` | MECHANICAL | WARNING (4) | RPM CV $> 2.2\%$, high torque ripple | Inspect mounts/blades, avoid resonant speeds |
| `FAULT_GOVERNOR_HUNTING` | MECHANICAL | CAUTION (2) | 1-3 Hz RPM oscillation, hunting amplitude $> 80\,\text{RPM}$ | Adjust propeller lever outside deadband |
| `FAULT_CYLINDER_MISFIRE` | MECHANICAL | CRITICAL (5) | Instantaneous torque loss $> 25\%$, EGT plunge | Reduce load, land at nearest airfield |
| `FAULT_SENSOR_DRIFT` | INSTRUMENTATION | ADVISORY (2) | Single channel residual without cross-state corroboration | Recalibrate sensor post-flight |
| `FAULT_SENSOR_DROPOUT_OR_STUCK` | INSTRUMENTATION | CAUTION (3) | Sensor quality gate failure (zero variance, bounds breach) | Quarantine channel, use digital twin observer |

---

### 4. Verification & Capability Mapping

Each fault mode is registered in `configs/fault_taxonomy.yaml` and mapped in `data/manifests/fault_capability_registry.csv` with explicit verification boundaries, preventing unsupported diagnostic assertions.
