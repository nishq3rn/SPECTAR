# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Existing System Review & Parameter Availability Audit
**Document ID:** `SPEC-DOC-142`  
**Classification:** Systems Engineering Audit & Parameter Verification  
**Subsystem:** Mission Reliability (`mission_reliability/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Purpose

Phase 10 of Project SPECTAR introduces the **Mission Reliability Analysis, Engine-Health Impact Modelling and Mission-Risk Assessment** layer. 

Before implementing mission-level reasoning, a comprehensive audit of all existing models and specifications (Phases 0–9) was performed to determine which engine, aircraft, and mission parameters are **verified and available**, which are **model-estimated**, and which are **unavailable**.

In strict adherence to aerospace systems engineering principles:
- **No Fabricated Aircraft Specs:** Parameters relating to the airframe (e.g. fuel tank capacity, cruise speed, empty weight, glide ratio, payload) belong to the aircraft, not the engine type certificate (EASA TCDS E.200).
- **Explicit Parameter Distinction:** When aircraft or mission parameters are required for mission feasibility, they must either be user-configured with documented provenance or explicitly marked as `UNAVAILABLE`.
- **Zero Hallucinated Numbers:** SPECTAR will never invent missing parameters or present plausible-looking defaults as certified aircraft truths.

---

### 2. Parameter Availability Registry

The following table summarizes the operational status and provenance of all parameters relevant to Phase 10:

| Parameter | Value / Range | Unit | Source | Confidence | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Takeoff Engine Power** | 132.0 (177.0) | kW (HP) | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Max Continuous Power**| 126.0 (169.0) | kW (HP) | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Max Continuous RPM** | 3,880 | RPM | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Propeller Reduction Ratio**| 1.690 : 1 | - | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Displacement** | 1,991 (1.991) | cm³ (L) | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Max Coolant Temperature**| 105.0 | °C | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Max Oil Temperature** | 140.0 | °C | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Min Oil Pressure (Idle)**| 1.00 | bar | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Min Oil Pressure (Normal)**| 2.50 | bar | EASA TCDS E.200 Issue 12 | Certified / High | **VERIFIED** |
| **Instantaneous Fuel Flow** | Telemetry Stream | L/h | Sensor `SENS_FUEL_01` / CRDI | Telemetry / High | **VERIFIED** |
| **Fuel Density (Jet A-1)** | 840.0 | kg/m³ | ASTM D1655 at 15°C | Standard / High | **VERIFIED** |
| **Model Estimated Power** | Observer Vector | kW | Physics Model `brake_power_kw` | Analytical / Medium | **MODEL_ESTIMATED** |
| **Aircraft Fuel Capacity** | *Airframe Dependent* | L / kg | Aircraft Flight Manual (AFM) | Profile-Dependent | **CONFIGURED_OR_UNAVAILABLE** |
| **Aircraft Cruise Speed** | *Airframe Dependent* | km/h (KTAS) | Aircraft Flight Manual (AFM) | Profile-Dependent | **CONFIGURED_OR_UNAVAILABLE** |
| **Aircraft Mission Duration**| *Mission Dependent* | min / h | Mission Profile Input | Profile-Dependent | **CONFIGURED_OR_UNAVAILABLE** |
| **Aircraft Operating Altitude**| Telemetry / Profile | m (ft) | Telemetry Sensor / Profile | Ingested / Profile | **CONFIGURED_OR_INGESTED** |
| **Aircraft Empty/Gross Weight**| *Airframe Dependent*| kg | Aircraft Flight Manual (AFM) | Profile-Dependent | **UNAVAILABLE_AT_ENGINE_LEVEL** |
| **Target Engine Failure Rate ($\lambda$)**| *Empirical Population*| Failures/FH | Teardown / Fleet Records | Insufficient Data | **UNAVAILABLE_EMPIRICALLY** |

---

### 3. Review of Upstream Interface Touchpoints

1. **Phase 6 AI Models (`ml/`):** Provides anomaly flags (`is_anomaly`), multi-class predicted faults (`predicted_class`), and confidence scores.
2. **Phase 7 Physics Model (`physics/`):** Provides dynamic engine outputs (`EngineOutputs`), observer residuals ($r_i, z_i$), brake power ($P_{\text{brake}}$), indicated torque ($\tau_{\text{ind}}$), BSFC, and thermal margins.
3. **Phase 8 Telemetry (`telemetry/`):** Provides canonical aligned telemetry messages, multi-rate buffering, quality reports (`ChannelQualityReport`), and system events (`TelemetryEvent`).
4. **Phase 9 Diagnostics (`diagnostics/`):** Provides verified fault hypotheses (`FaultHypothesis`), Engine Health Index (EHI 0-100), subsystem health scores (`LUBRICATION`, `COOLING`, `FUEL`, `INDUCTION`, `MECHANICAL`, `INSTRUMENTATION`), and degradation velocity ($d(EHI)/dt$).

---

### 4. Architectural Boundaries for Phase 10

Phase 10 connects these upstream outputs directly to mission objectives without inventing missing airframe attributes. If an operator requests endurance analysis but provides no fuel tank capacity, SPECTAR will calculate total fuel consumed and rate of consumption, while honestly stating that remaining endurance cannot be determined without initial fuel capacity.
