# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Existing System Integration Audit & Multi-Source Interface Matrix
**Document ID:** `SPEC-DOC-121`  
**Classification:** Systems Architecture & Interface Specification  
**Subsystem:** Diagnostic Layer (`diagnostics/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Purpose

The objective of **Phase 9** is to construct an evidence-driven, scientifically defensible diagnostic and health-assessment layer for Project SPECTAR. Rather than creating isolated or duplicate evaluation routines, Phase 9 serves as the unifying synthesis layer that fuses:
1. **Telemetry & Sensor Quality Gating (Phase 8):** Real-time ingestion, time alignment, multi-rate buffering, and channel quality classification (`HEALTHY`, `DEGRADED`, `STUCK_VALUE`, `OUT_OF_BOUNDS`, `SUSPECT_SPIKE`, `DROPOUT`).
2. **Physics-Based Digital Twin (Phase 7):** Deterministic thermodynamic, mechanical, and hydraulic state observer generating physical state estimates, raw observer residuals $r_i = y_{\text{obs}, i} - y_{\text{exp}, i}$, and normalized $z$-score residuals $z_i = r_i / \sigma_i$.
3. **Machine Learning Model Registry (Phase 6):** Supervised fault classification (`RandomForest`, `LightGBM`, `MLP`), unsupervised anomaly detection (`IsolationForest`, `Autoencoder`, `Z-Score`), and sensor fault isolation models.

This audit establishes the explicit architectural interfaces, data flows, and non-destructive integration touchpoints across the entire repository.

---

### 2. Upstream Interface Mapping

```
+----------------------------------------------------------------------------------------------------+
|                                    PROJECT SPECTAR UPSTREAM INTERFACES                             |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ PHASE 8: Telemetry & Quality Engine ]                                                           |
|  - ChannelQualityReport: Per-channel validity status, stuck counts, rate-of-change, out-of-bounds    |
|  - TelemetryMessage: Canonical aligned telemetry frame (speed, MAP, temps, pressures, fuel flow)    |
|  - TelemetryEventQueue: Event notifications for dropouts, spikes, and connection state              |
|                                     │                                                              |
|                                     ▼                                                              |
|  [ SENSOR QUALITY GATING (Phase 9 Pre-Filter) ]                                                    |
|  - Quarantines compromised channels before physics or AI evaluation                                |
|  - Suppresses false-positive mechanical alarms caused by sensor dropout or electrical noise        |
|                                     │                                                              |
|                  ┌──────────────────┴──────────────────┐                                           |
|                  ▼                                     ▼                                           |
|  [ PHASE 7: Physics Digital Twin ]   [ PHASE 6: AI Inference Service ]                            |
|  - DigitalTwinCore.step()             - PredictionService.predict()                                |
|  - EngineState estimation             - Task A: Anomaly Detection (score, is_anomaly)              |
|  - Observer residuals ($r_i, z_i$)   - Task B: Fault Classification (probabilities, predicted_cls) |
|  - Physical boundary violations       - Task C: Sensor Fault Isolation                             |
|                  │                                     │                                           |
|                  └──────────────────┬──────────────────┘                                           |
|                                     ▼                                                              |
|  [ PHASE 9: Evidence-Driven Multi-Source Decision Fusion Engine ]                                  |
|  - Evidence Schema & Provenance Tracker                                                            |
|  - Fault Hypothesis Lifecycle Manager                                                              |
|  - Temporal Persistence & Hysteresis Filters                                                       |
|  - Multi-Dimensional Engine Health Index (EHI)                                                      |
|  - Explainable Diagnostic Rationale Generator                                                      |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. Repository Component Inventory & Reuse Verification

| Component | Source File Path | Phase 9 Integration Role | Modification Required? |
| :--- | :--- | :--- | :--- |
| `SensorQualityMonitor` | [telemetry/quality/sensor_quality.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/quality/sensor_quality.py) | Provides gating flags; bad channels immediately disqualify physics/AI fault claims | None (Reused as-is) |
| `DigitalTwinCore` | [physics/digital_twin/twin_core.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/twin_core.py) | Computes observer states and residuals $r_i$ for thermodynamic comparison | None (Reused as-is) |
| `EngineOutputs` | [physics/engine/engine_state.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/engine/engine_state.py) | Supplies structured residual dicts and raw physics states | None (Reused as-is) |
| `PredictionService` | [ml/inference/prediction_service.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/ml/inference/prediction_service.py) | Evaluates multi-class classification and anomaly scores | None (Reused as-is) |
| `StateHistoryRepository` | [telemetry/storage/state_history_repository.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/storage/state_history_repository.py) | Queries recent twin state vectors for trend analysis and historical replay | None (Reused as-is) |
| `DatabaseSchema` | [backend/app/database/schema.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/database/schema.py) | Persists diagnostic assessments and fault hypotheses | Extended (Schema Version 3) |

---

### 4. Domain Firewall Enforcement in Phase 9

In strict compliance with Project SPECTAR core mandates:
- **Aero-Piston vs. Non-Aero Domains:** Datasets originating from automotive (`engine_fault_db`), marine diesel (`marine_engine`), electric UAVs (`alfa_electric_uav`), or turbofans (`nasa_cmapss`) are strictly blocked from generating certified aero-piston diagnoses.
- **Hypothesis Labeling:** An unverified fault classification is recorded as `SUSPECTED` until corroborating evidence from physics residuals and temporal persistence elevates it to `EVALUATING` or `CONFIRMED_BY_EVIDENCE`.
- **Epistemic Uncertainty Tracking:** Any telemetry frame lacking critical sensors (e.g. CHT, oil pressure) or originating from uncalibrated operational profiles incurs an explicit epistemic uncertainty penalty, reducing diagnostic confidence.

---

### 5. Architectural Verification

This integration audit confirms that all necessary telemetry, physics observer, and machine learning interfaces exist, are fully tested, and are directly consumable by the `diagnostics/` package.
