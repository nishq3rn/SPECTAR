# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Sensor Quality Gating, Pre-Filtering & False-Positive Prevention
**Document ID:** `SPEC-DOC-124`  
**Classification:** Telemetry Signal Integrity & Diagnostic Pre-Processing  
**Subsystem:** Diagnostic Layer / Evidence Validation (`diagnostics/evidence/evidence_validator.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Gating Mandate

In aerospace engine health monitoring, transducer artifacts (transient electrical spikes, frozen ADC counts, cable disconnects, calibration drifts) are frequently misinterpreted as catastrophic physical engine failures. For example:
- A thermocouple wire break ($T_{\text{coolant}} \to -40^\circ\text{C}$ or $+999^\circ\text{C}$) could trigger an emergency coolant overheat or thermal plunge alarm.
- An oil pressure transducer stuck at $0.0\,\text{bar}$ would prompt an immediate in-flight shutdown and ditching decision.

Project SPECTAR mandates that **Sensor Quality Gating (Stage 1)** must validate all telemetry channels before any physics residual observer or AI classification model can assert a mechanical or thermodynamic fault hypothesis.

---

### 2. Gating Architecture & Channel Quarantine

```
[ Ingested Telemetry Channel ]
               │
               ▼
   [ Sensor Quality Assessment (Phase 8) ]
   - Boundary Check (min_physical <= x <= max_physical)
   - Stuck Value Detector (variance over window < eps)
   - Spike Filter (dx/dt > max_rate_of_change)
   - Dropout / Missing Check
               │
               ├────────────────────────────────────────┐
               ▼ (Status != HEALTHY)                   ▼ (Status == HEALTHY)
   [ QUARANTINE CHANNEL ]                  [ PASS TO DIAGNOSTIC PIPELINE ]
   - Invalidate downstream physics residuals   - Physics Residual Evaluation
   - Invalidate AI mechanical predictions       - AI Fault Classification
   - Emit FAULT_SENSOR_DROPOUT_OR_STUCK         - Multi-Source Decision Fusion
   - Failover to Twin Observer State
```

---

### 3. Channel-to-Fault Dependency Gating Matrix

When a channel is flagged as degraded, the `EvidenceValidator` quarantines any evidence targeting the corresponding physical fault modes:

| Degraded Channel | Quarantined Fault Modes | Fallback Operational Action |
| :--- | :--- | :--- |
| `oil_pressure_bar` | `FAULT_OIL_PRESS_LOSS`, `FAULT_OIL_OVERHEAT` | Suppress mechanical bearing seizure alarm; switch to oil temperature and acoustic indicators; flag transducer service. |
| `coolant_temperature_c` | `FAULT_RAD_FOULING`, `FAULT_COOLANT_LEAK` | Suppress radiator fouling alarm; monitor CHT cylinder balance; flag thermocouple failure. |
| `manifold_pressure_bar` | `FAULT_INTAKE_RESTRICTION`, `FAULT_TURBO_WASTEGATE` | Suppress boost loss alarm; calculate synthetic MAP from throttle position and RPM. |
| `fuel_flow_lph` | `FAULT_INJECTOR_COKING`, `FAULT_FUEL_PRESSURE_DROP` | Suppress injector coking alarm; infer fuel rate from FADEC rail pressure and pulse width. |
| `engine_speed_rpm` | `FAULT_HIGH_VIBRATION`, `FAULT_GOVERNOR_HUNTING`, `FAULT_CYLINDER_MISFIRE` | Disqualify all mechanical speed-dependent diagnostics; switch to secondary Hall pickup channel. |

---

### 4. Implementation Reference

The gating logic is implemented in [diagnostics/evidence/evidence_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/evidence/evidence_validator.py) via `EvidenceValidator.validate_evidence()`. Quarantined items are tagged with explicit rationale and audited in the response payload.
