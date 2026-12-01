# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Existing Frontend and Backend Integration Audit
**Document ID:** `SPEC-DOC-160`  
**Classification:** Systems Integration & Software Architecture  
**Subsystem:** Frontend Ground Control Station (`frontend/`) & Backend API (`backend/app/api/v1/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Purpose

Phase 11 of Project SPECTAR delivers the **Complete Frontend Implementation, Backend Integration, Real-Time Monitoring Interface and Unified User Experience**.

Prior phases (Phases 0–10) engineered the deep multi-physics models, telemetry ingestion pipelines, AI classifiers, sensor-quality gating, multi-source evidence fusion, health indexing, and mission reliability calculators. In Phase 1, the frontend was initialized with structural scaffolding and placeholder states (`EMPTY_STATES`). 

This audit establishes a strict, verified inventory of all backend capabilities and API endpoints, mapping each directly to its planned frontend interface element.

---

### 2. Integration Capability Inventory

| Capability | Backend Implementation | Verified REST API Endpoint | Phase 11 Frontend Implementation |
| :--- | :--- | :--- | :--- |
| **System Health & Gateway Status** | `backend.app.database.connection`, `backend.app.config.settings` | `GET /api/v1/health`<br>`GET /api/v1/health/detailed` | TopBar status indicator, AppLayout connectivity badge, Settings gateway monitor. |
| **System Info & Manifest** | `backend.app.api.v1.system`, `configs/` | `GET /api/v1/system/info`<br>`GET /api/v1/system/status` | Settings view, engine configuration panel, certified limits display. |
| **Sensor Registry & Units** | `configs/sensor_registry.yaml`, `telemetry.validation` | `GET /api/v1/telemetry/sensors` | Dynamic channel selector, unit conversion, range limit indicators. |
| **Real-Time Telemetry Streaming** | `telemetry.streaming.stream_processor`, `BoundedMessageQueue` | `GET /api/v1/telemetry/latest`<br>`GET /api/v1/telemetry/status` | Live Telemetry page, gauges, multi-channel time-series charts. |
| **Recorded Telemetry Replay** | `telemetry.sources.recorded_replay.RecordedReplayAdapter` | `POST /api/v1/replay/start`<br>`POST /api/v1/replay/pause`<br>`POST /api/v1/replay/resume`<br>`POST /api/v1/replay/stop`<br>`POST /api/v1/replay/step`<br>`POST /api/v1/replay/speed`<br>`GET /api/v1/replay/status` | Replay Control Bar (Play, Pause, Step, Stop, Scrub, Speed multiplier 0.5x–10x). |
| **Digital Twin State & Residuals** | `physics.engine.austro_ae330`, `telemetry.twin_integration` | `GET /api/v1/telemetry/latest`<br>`GET /api/v1/telemetry/history` | Digital Twin 2D/3D schematic, measured-vs-expected table, residual meters, z-scores. |
| **Sensor Quality & Channel Health** | `telemetry.validation.stream_quality_auditor`, `sensor_quality_gating` | `GET /api/v1/telemetry/latest`<br>`GET /api/v1/telemetry/events` | Sensor quality badges (STUCK, NOISE, SPIKE, HEALTHY), data freshness timer. |
| **AI Anomaly & Fault Inference** | `ml.models.anomaly`, `ml.models.classifiers`, `diagnostics.ai_integration` | `GET /api/v1/diagnostics/latest`<br>`POST /api/v1/diagnostics/evaluate` | Anomaly alert badge, classified fault probabilities, model version tags. |
| **Diagnostic Evidence Fusion** | `diagnostics.fusion.evidence_fusion_engine`, `hypothesis_manager` | `GET /api/v1/diagnostics/hypotheses`<br>`GET /api/v1/diagnostics/evidence/{id}` | Fault Diagnosis page, hypothesis cards, evidence explorer (supporting vs conflicting). |
| **Engine Health Index (EHI)** | `diagnostics.health.health_index_calculator`, `health_service` | `GET /api/v1/diagnostics/latest`<br>`GET /api/v1/diagnostics/health-history` | Health gauge (0–100), subsystem breakdown bars (Cooling, Lube, Fuel, etc.), EHI velocity. |
| **Predictive Health Trends** | `diagnostics.predictive.trend_analyzer`, `reliability_model` | `GET /api/v1/diagnostics/health-history`<br>`GET /api/v1/telemetry/history` | Predictive Analysis page, EHI projection to mission completion, uncertainty bands. |
| **Mission Profiles & Segments** | `mission_reliability.profiles.mission_profile`, `profile_validator` | `GET /api/v1/mission/profiles`<br>`GET /api/v1/mission/profiles/{id}`<br>`POST /api/v1/mission/profiles` | Mission profile selector, flight segment timeline (takeoff, climb, cruise, loiter). |
| **Mission Feasibility & Risk** | `mission_reliability.assessment.mission_assessor`, `risk_assessor` | `POST /api/v1/mission/assess`<br>`GET /api/v1/mission/latest`<br>`GET /api/v1/mission/risk-contributors` | Mission Reliability dashboard, risk category pill (NOMINAL/ELEVATED/HIGH/CRITICAL), constraints. |
| **Fuel Endurance & Power Margins** | `mission_reliability.fuel`, `mission_reliability.performance` | `POST /api/v1/mission/fuel-analysis`<br>`POST /api/v1/mission/power-margin` | Remaining flight endurance gauge, segment power surplus/deficit chart. |
| **Mission Scenario Comparator** | `mission_reliability.scenarios.scenario_comparator` | `POST /api/v1/mission/scenarios/compare` | What-If scenario toggle (Baseline, Thermal Fault, Oil Emergency, Sensor Loss). |
| **Historical Events & Telemetry** | `telemetry.storage`, `diagnostics.storage` | `GET /api/v1/telemetry/history`<br>`GET /api/v1/telemetry/events`<br>`GET /api/v1/datasets` | Historical Data explorer, filterable events table, flight log dataset viewer. |
| **Mission & Health Reports** | `mission_reliability.reports.report_generator`, `diagnostics` | `GET /api/v1/mission/report/{id}` | Reports page, 6-section briefing viewer, Markdown export, JSON download. |

---

### 3. Frontend Architecture Transition

In Phase 1, `App.tsx` mapped navigation clicks to `EMPTY_STATES` fallback cards. 
In Phase 11, each view is replaced with an engineered, connected page component:
1. `OverviewPage`: Master executive cockpit consolidating engine state, health, active alerts, and quick telemetry.
2. `LiveMonitoringPage`: Multi-channel telemetry gauges, time-series charts, and replay controls.
3. `DigitalTwinPage`: Interactive Austro AE330 2D/3D component view, measured-vs-expected comparison, and physical residuals.
4. `EngineHealthPage`: EHI score, subsystem health breakdown, and degradation rate monitoring.
5. `FaultDiagnosisPage`: Active hypotheses list, multi-source evidence inspector, and engineering explanations.
6. `PredictiveAnalysisPage`: Historical residual drift, forward projection, and uncertainty bounds.
7. `MissionReliabilityPage`: Mission profile timeline, segment power margins, fuel endurance, and risk contributors.
8. `HistoricalDataPage`: Paginated flight telemetry logs, event history, and dataset browser.
9. `ReportsPage`: Formal 6-section mission and engine debriefings with export options.
10. `SettingsPage`: Target engine specifications (EASA TCDS E.200), telemetry gateway options, and diagnostics tuning.

---

### 4. Technical Guardrails & Scope Boundaries
- **No Fabricated Data:** Telemetry values, EHI percentages, and fault hypotheses are pulled strictly from backend endpoints.
- **Explicit Unavailable State:** When airframe fuel capacity or specific sensors are unconfigured, views explicitly display `UNAVAILABLE` rather than defaulting to 0 or arbitrary numbers.
- **No Hardware Falsehoods:** Telemetry sourced from replay or simulation is clearly badged as `RECORDED_REPLAY` or `SYNTHETIC_SIMULATION`; never disguised as live hardware.
