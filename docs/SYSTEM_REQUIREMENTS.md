# PROJECT SPECTAR: SYSTEM REQUIREMENTS SPECIFICATION (SRS)

**Document ID:** SPECTAR-DOC-002  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Engineering Requirements Specification  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Scope & System Definition

This document establishes the formal engineering requirements for **Project SPECTAR**—an AI-enabled real-time digital twin system engineered for health monitoring, fault prediction, and mission reliability enhancement of aero-piston engines powering Medium Altitude Long Endurance (MALE) Unmanned Aerial Vehicles (UAVs).

The system continuously processes physical sensor telemetry, maintains a synchronized thermodynamic physics twin, calculates multi-dimensional residual vectors, isolates anomalous system deviations, classifies validated failure modes, and projects the operational impact onto mission completion and return-to-base (RTB) safety margins.

---

## 2. Functional Requirements (FR)

### Subsystem A: Data Ingestion & Registry (FR-100 Series)

- **FR-101 (Multi-Source Ingestion):** The system shall ingest flight recorder telemetry, test bench logs, and simulated data streams in Parquet, CSV, MAT, and JSON formats.
- **FR-102 (Source Identity Preservation):** Every ingested dataset record shall be tagged with immutable provenance metadata:
  - `source_id` (e.g., `NGAFID_GA`, `LIU_ICE_BENCHMARK`, `ENGINEFAULT_DB`, `MARINE_DIESEL`, `SPECTAR_SYNTHETIC`).
  - `engine_type` (e.g., `AUSTRO_E4P_AE330`, `ROTAX_914F`, `OPEL_C14NE`, `MATSUI_MU323`).
  - `fidelity_tier` (`TIER_1_MEASURED`, `TIER_2_MODEL_ESTIMATE`, `TIER_3_SIMULATED`, `TIER_4_PREDICTION`).
- **FR-103 (Schema & Range Validation):** The ingestion pipeline shall validate sensor bounds, column types, and timestamp strict monotonicity before passing data to downstream buffers.
- **FR-104 (Sampling Frequency Normalization):** The ingestion system shall support native sampling rates from 1 Hz (flight loggers) to 100+ Hz (vibration channels) and provide deterministic time-alignment and resamplers.
- **FR-105 (Missing Value Handling):** The ingestion pipeline shall detect dropped packets and sensor gaps; gaps $< 3$ seconds shall be linearly interpolated with an explicit data quality flag; gaps $\ge 3$ seconds shall transition the affected channel to `STATUS_DROPPED`.

### Subsystem B: Data Engineering & Residual Preprocessing (FR-200 Series)

- **FR-201 (Transient Flight Detection):** The system shall compute throttle rate-of-change ($\frac{d\text{Throttle}}{dt}$) and engine acceleration ($\frac{d\text{RPM}}{dt}$) to classify operational states into `STEADY_STATE` or `TRANSIENT`.
- **FR-202 (Physics-Normalized Residual Generation):** For each monitored channel $i$, the engine shall calculate:
  $$\Delta y_i(t) = y_i^{\text{measured}}(t) - y_i^{\text{physics}}(t)$$
  and normalize it by the calibrated healthy standard deviation $\sigma_i^{\text{healthy}}(\text{OP})$:
  $$z_i(t) = \frac{\Delta y_i(t) - \mu_i^{\text{healthy}}(\text{OP})}{\sigma_i^{\text{healthy}}(\text{OP})}$$
- **FR-203 (Rolling Statistical Features):** The preprocessing engine shall compute rolling window metrics (window sizes: 10s, 30s, 120s):
  - Rolling mean residual: $\bar{r}_i(t)$
  - Rolling residual variance ratio: $\frac{\sigma_{\text{roll}}^2}{\sigma_{\text{nominal}}^2}$
  - Trend velocity: $\frac{dz_i}{dt}$ (z-score change per minute)
- **FR-204 (Persistence Accumulator):** Anomaly counters shall track the continuous duration $t_{\text{persist}}$ during which $|z_i(t)| > \tau_{\text{threshold}}$ to eliminate transient noise spikes.
- **FR-205 (Cross-Channel Covariance):** The pipeline shall compute pairwise cross-correlations across coupled physical pairs (e.g., $\text{Corr}(\text{EGT}, \text{CHT})$, $\text{Corr}(\text{OilP}, \text{OilT})$).

### Subsystem C: Physics-Based Engine Modeling (FR-300 Series)

- **FR-301 (Atmospheric Model):** The model shall implement the International Standard Atmosphere (ISA) equations up to 35,000 ft, computing ambient pressure $P_{\text{amb}}(h)$, temperature $T_{\text{amb}}(h)$, and air density $\rho_{\text{amb}}(h)$.
- **FR-302 (Induction & Turbocharger Dynamics):** The physics model shall compute manifold absolute pressure (MAP) and mass airflow (MAF) as a function of throttle angle, wastegate position, compressor pressure ratio, and intercooler thermal efficiency:
  $$\dot{m}_{\text{air}} = \eta_v \cdot \frac{P_{\text{manifold}} \cdot V_d \cdot N}{2 \cdot R \cdot T_{\text{manifold}}}$$
- **FR-303 (Combustion & Thermal Rejection):** The model shall estimate expected CHT and EGT based on fuel mass injection, air-fuel equivalence ratio ($\lambda$), indicated thermal efficiency ($\eta_{\text{th}}$), and convection heat transfer to coolant:
  $$\dot{Q}_{\text{coolant}} = h_{\text{cool}} \cdot A_{\text{cyl}} \cdot (T_{\text{comb}} - T_{\text{coolant}})$$
- **FR-304 (Lubrication System Physics):** The model shall project nominal oil temperature and pressure based on engine load, crankshaft speed, oil viscosity-temperature curves, and oil cooler ram-air airflow.
- **FR-305 (Mechanical Power & Torque):** The model shall calculate brake power $P_{\text{brake}} = 2\pi N \tau_{\text{brake}}$ and match it against variable-pitch propeller absorption power curves.

### Subsystem D: Artificial Intelligence & Residual Prognostics (FR-400 Series)

- **FR-401 (Normal Operating Baseline):** Unsupervised models (Gaussian Mixture Models, Principal Component Analysis) shall define the multi-dimensional healthy manifold under all certified operating conditions.
- **FR-402 (Residual Anomaly Detection):** An anomaly detection ensemble (Isolation Forest, One-Class SVM) shall process normalized residual vectors $\mathbf{z}(t)$ and generate a continuous engine anomaly score $S_{\text{anom}}(t) \in [0.0, 1.0]$.
- **FR-403 (Fault Classification):** A multi-class classifier (Gradient Boosted Trees / LightGBM) shall map anomalous residual vectors to validated fault categories:
  - `INJECTOR_COKING_OR_LEAK`
  - `CYLINDER_COMPRESSION_LOSS`
  - `COOLING_SYSTEM_DEGRADATION`
  - `LUBRICATION_LOSS_OR_WEAR`
  - `INDUCTION_LEAK_OR_SENSOR_BIAS`
  - `NORMAL_OPERATION`
- **FR-404 (Diagnostic Feature Attribution):** For every detected anomaly, the model shall output top contributing sensor channels with percentage contribution (SHAP values or normalized residual weights).
- **FR-405 (Remaining Useful Life Estimation):** Where degradation trajectories are present, the prognostics engine shall estimate Remaining Useful Life (RUL in flight hours) with $90\%$ confidence bounds $[RUL_{\text{lower}}, RUL_{\text{upper}}]$.

### Subsystem E: Real-Time Digital Twin State Machine (FR-500 Series)

- **FR-501 (Continuous State Vector):** The digital twin shall maintain an internal synchronized state vector $\mathbf{S}_{\text{twin}}(t)$ updated at $\ge 1\text{ Hz}$:
  $$\mathbf{S}_{\text{twin}}(t) = \{ \mathbf{x}_{\text{measured}}, \mathbf{x}_{\text{estimated}}, \boldsymbol{\Delta y}, \mathbf{z}_{\text{score}}, S_{\text{anom}}, \text{FaultHypotheses}, \text{HealthIndex} \}$$
- **FR-502 (Synchronization Quality Index):** The twin shall compute a sync quality metric $Q_{\text{sync}} \in [0, 100]\%$ based on telemetry latency, packet jitter, and physics residual magnitude.
- **FR-503 (Virtual Parameter Adaptation):** The digital twin shall track long-term wear parameters (e.g., progressive ring blow-by coefficient $\kappa_{\text{wear}}$, radiator fouling factor $F_{\text{cool}}$) through recursive parameter estimation.

### Subsystem F: Mission Reliability & RTB Decision Engine (FR-600 Series)

- **FR-601 (Health Index Synthesis):** The system shall synthesize a composite Engine Health Index ($HI \in [0, 100]\%$) combining ML anomaly scores, persistence penalties, and critical limit margins.
- **FR-602 (Flight Envelope Impact Analysis):** The engine shall compute degraded maximum available power ($P_{\text{max\_avail}}$) and the resulting degraded service ceiling ($h_{\text{ceiling}}$).
- **FR-603 (Return-To-Base (RTB) Advisory):** The decision engine shall evaluate four discrete operational alert levels:
  - `LEVEL_0_NOMINAL`: Full mission continuation authorized.
  - `LEVEL_1_ADVISORY`: Minor residual drift detected; continue mission with enhanced logging.
  - `LEVEL_2_CAUTION`: Developing fault confirmed; restrict high-power climb; evaluate loiter abort.
  - `LEVEL_3_CRITICAL_RTB`: Immediate Return-To-Base or divert to nearest emergency waypoint mandated.
- **FR-604 (Endurance vs Degradation Projector):** The engine shall cross-reference current fuel burn rate, remaining fuel mass, and degradation progression rate to compute safe remaining loiter duration.

### Subsystem G: Backend & Streaming Architecture (FR-700 Series)

- **FR-701 (FastAPI Service Layer):** The backend shall expose an OpenAPI 3.1 compliant REST API for system health, dataset inventory, replay control, and historical queries.
- **FR-702 (Bi-Directional Telemetry WebSocket):** The system shall stream real-time frames at 1–10 Hz via `/ws/telemetry/{session_id}` with payload latency $< 50\text{ ms}$.
- **FR-703 (Session & Replay Management):** The backend shall provide endpoints to pause, step, rewind, fast-forward, and inject faults into replayed telemetry streams.
- **FR-704 (Ring Buffer Persistence):** The backend shall maintain an in-memory circular ring buffer of the last 3,600 telemetry frames (1 hour at 1 Hz) for instant transient analysis.

### Subsystem H: Aerospace Frontend Interface (FR-800 Series)

- **FR-801 (Aerospace Visual Identity):** The UI shall adhere to the Midnight Navy / Electric Blue / Ice White design system with zero ungrounded decorative widgets.
- **FR-802 (Core Views):** The interface shall provide 12 dedicated views: Mission Control, Engine Overview, Live Telemetry, Digital Twin, Health Monitoring, Fault Diagnosis, Predictive Maintenance, Model Performance, Mission Reliability, Data Laboratory, SPECTAR Assistant, and System Configuration.
- **FR-803 (Interactive 3D Engine Component):** The Digital Twin view shall render a 3D aero-piston engine model mapping cylinder-by-cylinder temperatures, oil flow paths, and localized fault highlights in real time.
- **FR-804 (Live Sensor Strips):** The Telemetry view shall render high-density oscilloscope-style strips with nominal physics expectation bands overlaid against measured lines.

### Subsystem I: SPECTAR Voice Assistant (FR-900 Series)

- **FR-901 (Wake Word Detection):** The assistant shall activate upon local client-side detection of the wake phrase **"SPECTAR"**.
- **FR-902 (Natural Language Query Parsing):** The assistant shall answer domain-specific queries (e.g., *"SPECTAR, what is the current CHT residual on Cylinder 3?"*, *"SPECTAR, report mission risk level"*).
- **FR-903 (Voice Audio Feedback):** The assistant shall generate speech audio responses using browser/local SpeechSynthesis API or high-fidelity neural TTS.
- **FR-904 (Manual Fallback):** The UI shall provide a physical push-to-talk button and text input box in the event of microphone unavailability.

---

## 3. Non-Functional Requirements (NFR)

```
+----------------------------------------------------------------------------------------------------+
|                               NON-FUNCTIONAL PERFORMANCE TARGETS                                   |
+--------------------+-----------------------------+-------------------------------------------------+
| Metric             | Target                      | Verification Method                             |
+--------------------+-----------------------------+-------------------------------------------------+
| End-to-End Latency | < 100 ms (Telemetry to UI)  | Automated timestamp delta benchmarks            |
| Physics Model Step | < 15 ms per state update    | High-resolution timer execution logs            |
| AI Inference Step  | < 25 ms per feature vector  | Batch and streaming model inference profiling   |
| WebSocket Jitter   | < 10 ms variance            | Network packet arrival statistical analysis     |
| UI Frame Rate      | 60 FPS steady (3D canvas)   | Chrome DevTools performance traces              |
| Memory Footprint   | < 512 MB backend process    | Process memory profiling under 10k frame replay |
+--------------------+-----------------------------+-------------------------------------------------+
```

- **NFR-1 (Determinism & Reproducibility):** Every model training pipeline and physics simulation step shall use fixed seed configurations and versioned configuration files (`.yaml` / `.json`).
- **NFR-2 (Safety-Critical Philosophy):** Under no circumstances shall an unhandled software exception in the AI model cause the telemetry stream or digital twin to crash. The system shall capture exceptions and enter `FALLBACK_CONVENTIONAL_MONITORING`.
- **NFR-3 (Data Provenance & Traceability):** Every metric displayed on the frontend shall be traceable to its mathematical or empirical origin. No simulated values shall be presented as real measured flight test data.
- **NFR-4 (Security & Network Boundaries):** The API shall enforce strict input sanitization via Pydantic models, rate-limiting on ingestion endpoints, and secure local WebSocket bindings.

---

## 4. Sensor Coverage Matrix & Telemetry Specification

The following parameters constitute the core telemetry channels monitored by Project SPECTAR:

| Parameter Name | Channel Key | Physical Units | Nominal Operating Range | Sampling Rate | Primary Diagnostic Significance |
|---|---|---|---|---|---|
| Engine Rotational Speed | `rpm` | RPM | 1800 – 5800 RPM | 1 – 10 Hz | Power output, governor stability, overspeed |
| Throttle Demand | `throttle_percent` | % | 0.0 – 100.0 % | 1 – 10 Hz | Pilot/autopilot engine demand |
| Manifold Absolute Pressure | `map_kpa` / `map_bar` | kPa / bar | 30 – 250 kPa | 1 – 10 Hz | Turbocharger boost, induction leak |
| Cylinder Head Temp (1-4) | `cht_1` .. `cht_4` | °C | 80 – 180 °C | 1 Hz | Thermal loading, combustion balance, cooling |
| Exhaust Gas Temp (1-4) | `egt_1` .. `egt_4` | °C | 600 – 880 °C | 1 Hz | Fuel mixture, injector health, misfire |
| Oil Temperature | `oil_temp_c` | °C | 70 – 120 °C | 1 Hz | Bearing friction, heat dissipation, oil cooler |
| Oil Pressure | `oil_press_bar` | bar | 2.5 – 6.5 bar | 1 – 10 Hz | Lubrication integrity, relief valve, pump wear |
| Fuel Flow Rate | `fuel_flow_l_h` | L/h | 5.0 – 45.0 L/h | 1 Hz | Specific fuel consumption, injector coking |
| Fuel Delivery Pressure | `fuel_press_bar` | bar | 2.5 – 5.0 bar | 1 Hz | Fuel lift pump health, vapor lock, filter clog |
| Engine Vibration Level | `vibration_g` | g (RMS) | 0.05 – 1.8 g | 10 – 100 Hz | Mechanical unbalance, bearing spalling, misfire |
| Manifold Air Temp (MAT) | `mat_c` | °C | 15 – 65 °C | 1 Hz | Intercooler performance, thermal efficiency |
| Electrical Bus Voltage | `bus_voltage_v` | V | 13.5 – 28.5 V | 1 Hz | Alternator health, electrical load |
| Ambient Pressure (Alt) | `p_amb_hpa` | hPa | 300 – 1013 hPa | 1 Hz | Atmospheric density calculation, flight level |
| Outside Air Temp (OAT) | `oat_c` | °C | -55 – +45 °C | 1 Hz | Ambient cooling capacity, thermal boundary |
| Indicated Airspeed (IAS) | `ias_kts` | knots | 60 – 150 kts | 1 Hz | Cowling ram-air cooling airflow estimation |

---

## 5. Flight Phase Taxonomy & Operating Envelope

Telemetry processing is contextualized across 8 standard flight phases:

```mermaid
stateDiagram-v2
    [*] --> START: Ground Aux Power
    START --> IDLE: Engine Start & Warmup
    IDLE --> TAXI: Low Power Maneuvering
    TAXI --> TAKEOFF: Full Throttle Climbout
    TAKEOFF --> CLIMB: Climb to Mission Altitude
    CLIMB --> CRUISE_LOITER: High-Altitude Extended Cruise
    CRUISE_LOITER --> DESCENT: Descent & Ingress
    DESCENT --> LANDING: Approach & Touchdown
    LANDING --> SHUTDOWN: Cool-Down & Engine Off
    SHUTDOWN --> [*]
```

Each flight phase applies unique baseline physics parameters:
- `TAKEOFF`: Maximum boost ($PR \approx 2.4$), high fuel flow, thermal transients allowed for 5 minutes maximum.
- `CRUISE_LOITER`: Lean of peak / economy governor control, steady-state thermal equilibrium, zero-tolerance for persistent positive residual drift in CHT/OilT.
- `DESCENT`: Low throttle, high airspeed ram-air cooling; risk of thermal shock ("shock cooling") monitored via $\frac{d\text{CHT}}{dt} < -0.5^\circ\text{C/s}$.
