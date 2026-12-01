# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## End-to-End Diagnostic Demonstration & Verification Scenarios
**Document ID:** `SPEC-DOC-140`  
**Classification:** Systems Integration & Verification Testing  
**Subsystem:** Diagnostic Layer / Integration (`tests/diagnostics/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Verification Strategy

The end-to-end diagnostic demonstration tests the unified pipeline across three canonical operational scenarios:
1. **Scenario 1: Nominal Flight Baseline.** All telemetry channels healthy, twin observer residuals near zero, zero false alarms, EHI stable at $\ge 95.0$.
2. **Scenario 2: Transducer Failure with Mechanical Suppression (Sensor Quality Gate Test).** A sudden coolant thermocouple dropout ($T_{\text{coolant}} = 0.0^\circ\text{C}$ or spike) occurs. The sensor quality gate flags the channel, emits `FAULT_SENSOR_DROPOUT_OR_STUCK`, and suppresses false radiator fouling alarms.
3. **Scenario 3: Multi-Source Acute Oil Pressure Collapse.** An actual lubrication line restriction triggers a negative oil pressure residual, AI classifier prediction, and low oil delivery ratio. The hypothesis advances from `SUSPECTED` to `EVALUATING` and `CONFIRMED_BY_EVIDENCE`, raising an `EMERGENCY` alert and dropping EHI below $40.0$.

---

### 2. Multi-Stage Execution Walkthrough (Scenario 3)

```
[ Frame 1 (t = 100.0s) ]
  - Ingested: Oil Pressure = 1.30 bar (Expected: 2.65 bar, r = -1.35 bar, z = -7.5)
  - Sensor Quality: HEALTHY (Transducer valid, genuine physical drop)
  - Gating: PASSED -> Dispatched to Physics Observer & AI Model
  - AI Classifier: Predicts OIL_PRESSURE_LOSS (conf = 0.88)
  - Fusion: Supporting Physics (0.96) + AI (0.88) -> Fused Confidence = 0.89
  - Hypothesis State: Transition None -> SUSPECTED (Frame 1)
  - EHI: 76.5 (ADVISORY)

[ Frame 2 (t = 101.0s) ]
  - Ingested: Oil Pressure = 1.25 bar, RPM = 2400 (Delivery Index = 1.04 bar/kRPM)
  - Persistence: 2 consecutive frames active
  - Fusion: Fused Confidence = 0.92
  - Hypothesis State: Transition SUSPECTED -> EVALUATING (Frame 2)
  - EHI: 58.2 (DEGRADED)

[ Frame 3 (t = 102.0s) ]
  - Ingested: Oil Pressure = 1.20 bar
  - Persistence: 3 consecutive frames active (Threshold met!)
  - Conflict Check: Conflicting evidence count = 0 (Passed!)
  - Hypothesis State: Transition EVALUATING -> CONFIRMED_BY_EVIDENCE
  - Severity Engine: ESCALATED -> EMERGENCY
  - Alert Manager: Emits Master Caution Alert "EMERGENCY: Oil Delivery Pressure Loss"
  - EHI: 34.0 (CRITICAL, Lubrication ceiling triggered)
  - Explainer: Formulates POH Emergency Action "Reduce engine power immediately; execute forced landing."
```

---

### 3. Traceability to Automated Test Suite

Every stage of this demonstration is codified in automated pytest modules in `tests/diagnostics/`:
- `test_sensor_quality_gating.py`
- `test_physics_residuals.py`
- `test_ai_integration.py`
- `test_evidence_fusion.py`
- `test_fault_hypotheses.py`
- `test_temporal_logic.py`
- `test_health_index.py`
- `test_diagnostic_api.py`
