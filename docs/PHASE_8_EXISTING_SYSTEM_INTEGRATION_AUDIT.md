# PROJECT SPECTAR — SPEC-DOC-099
## Existing System Integration Audit and Component Compatibility Report
**Document ID:** SPEC-DOC-099  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Systems Architecture & Component Integration Audit  
**Author:** Senior Real-Time Systems Architect & Integration Specialist

---

### 1. Executive Summary & Audit Objectives

Phase 8 integrates real-time telemetry streaming and sensor data ingestion into the Project SPECTAR architecture. In strict compliance with the engineering mandate:
- **No Duplicate Backend:** The existing FastAPI application framework (`backend/app/`) remains the single, authoritative service gateway.
- **No Duplicate Database:** The existing SQLite WAL database (`backend/app/database/`, `data/spectar.db`) is preserved and extended with telemetry-specific tables.
- **No Simplified Digital Twin:** The certified multi-physics Mean Value Engine Model and state observer developed in Phase 7 ([physics/digital_twin/twin_core.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/twin_core.py)) serves directly as the core state updater.
- **No Isolated AI Models:** Telemetry-driven feature extraction directly triggers the production inference interface ([ml/inference/prediction_service.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/ml/inference/prediction_service.py)).

`SPEC-DOC-099` details the component-by-component audit of Phases 0–7 and defines the exact compatibility touchpoints for Phase 8.

---

### 2. Subsystem Audit & Compatibility Matrix

| Project Layer | Existing Module Path | Phase Originated | Existing Capabilities & Interfaces | Phase 8 Extension & Integration Mechanism |
| :--- | :--- | :---: | :--- | :--- |
| **Backend Gateway** | `backend/app/main.py`<br>`backend/app/api/v1/` | Phase 1 | FastAPI 0.141, lifespan events, CORS, correlation middleware, error handlers. | Mount new REST and WebSocket routes (`/api/v1/telemetry`, `/api/v1/replay`) into existing `api_v1_router`. |
| **Persistence Layer**| `backend/app/database/connection.py`<br>`schema.py` | Phase 1 | `aiosqlite` WAL mode async manager, `INIT_STATEMENTS`, schema versioning. | Extend `schema.py` with `telemetry_observations`, `twin_state_snapshots`, and `telemetry_events` tables. |
| **Dataset Ingestion**| `ml/ingestion/` | Phase 2 | Raw dataset cataloging, format parsers, domain classification. | Leverage existing dataset paths for Mode A (recorded telemetry replay). |
| **Preprocessing** | `ml/preprocessing/` | Phase 3 | Schema validator, timestamp monotonic processing, unit conversions. | Re-use unit conversion formulas (`CONVERSION_FUNCTIONS`) inside ingestion pipeline. |
| **Feature Extraction**| `ml/features/`<br>`ml/feature_engineering/` | Phase 5 | Temporal features, rolling buffers, sensor semantic mapping. | Connect streaming buffer to trigger feature calculation on window closure. |
| **AI Inference** | `ml/inference/prediction_service.py`<br>`model_registry.py` | Phase 6 | `PredictionService.predict()`, task routing, input validation. | Trigger anomaly detection and fault classification when required feature windows are satisfied. |
| **Physics Digital Twin**| `physics/digital_twin/twin_core.py`<br>`state_updater.py` | Phase 7 | `DigitalTwinCore`, `update_from_telemetry()`, `step_simulation()`, residual engine. | Connect canonical normalised telemetry stream directly to `twin_core.update_from_telemetry()`. |
| **Reference Engine** | `configs/reference_engine.yaml`<br>`physics/engine/` | Phase 7 | Austro Engine AE330 specifications, limits, inertias, thermal parameters. | Re-use certified parameters and constraint checker for real-time sensor plausibility validation. |

---

### 3. Detailed Component Reuse Specifications

#### 3.1 Digital Twin State Engine Reuse
`DigitalTwinCore` implemented in Phase 7 encapsulates:
- Manifold filling differential equations ($dP_{\text{im}}/dt$).
- Mean-value rotational dynamics ($J_{\text{eff}} d\omega/dt$).
- 3-node thermal network ($T_{\text{cht}}, T_{\text{coolant}}, T_{\text{oil}}$).
- Expected behavior steady-state maps ($y_{\text{exp}}(t)$).
- Innovation residual calculations ($r_i(t) = y_{\text{obs},i} - y_{\text{exp},i}$, $z_i(t) = r_i / \sigma_i$).
- Aggregate physical health scoring ($H_{\text{eng}} \in [0, 100]$).

Phase 8 does **not** reimplement or approximate this physics model. The ingestion pipeline normalizes incoming telemetry packets into standard units and feeds them directly into `DigitalTwinCore.update_from_telemetry(packet)`.

#### 3.2 AI Model Prediction Service Reuse
`PredictionService` in [ml/inference/prediction_service.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/ml/inference/prediction_service.py) exposes a standardized `predict(task_id, telemetry, model_id, domain)` entrypoint. Phase 8 connects an asynchronous feature trigger that monitors incoming telemetry streams and dispatches inference requests without blocking real-time twin propagation.

#### 3.3 Database Schema Extension Strategy
The existing SQLite database (`data/spectar.db`) maintains `system_metadata`, `datasets`, `engine_configs`, `telemetry_sessions`, `model_registry`, and `audit_log`. Phase 8 adds:
1. `telemetry_observations`: Stores raw and normalized telemetry observations with source mode provenance.
2. `twin_state_snapshots`: Stores the persistent history of updated digital twin states, residuals, and health scores.
3. `telemetry_events`: Stores structured data-quality warnings, threshold exceedances, and operational notifications.

---

### 4. Compatibility Verification Plan

1. **Regression Safety:** Ensure that all 125 existing automated pytest tests and 4 Node.js frontend contract tests pass continuously.
2. **Performance Constraints:** Ingestion parsing, schema validation, and twin state updating must execute with mean latency $< 5\,\text{ms}$ per packet to support $20\,\text{Hz}$ real-time telemetry streaming.
3. **Clean Architecture:** Strict boundary isolation: source adapters do not contain physics math; the physics model does not contain protocol parsing logic.
