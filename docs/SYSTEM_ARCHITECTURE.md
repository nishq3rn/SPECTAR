# PROJECT SPECTAR — SYSTEM ARCHITECTURE MANUAL
## Document Identifier: `SYSTEM_ARCHITECTURE.md`
## Title: Comprehensive Technical Architecture & Component Interaction Specification
## System: AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability of Aero-Piston Engines in MALE UAVs
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Version: 1.0.0
## Date: 2026-11-18

---

### 1. System Context & High-Level Architecture

PROJECT SPECTAR is an end-to-end propulsion health management, digital twin simulation, and mission reliability system engineered for Medium-Altitude Long-Endurance (MALE) Unmanned Aerial Vehicles (UAVs). It operates across the telemetry ingestion boundary, physical digital twin state estimation, multi-model AI inference, Dempster-Shafer evidence fusion, mission-level return-to-base (RTB) evaluation, and natural-language ground station control.

```mermaid
graph TD
    subgraph Propulsion_Telemetry["Propulsion & Telemetry Ingestion"]
        A["Austro AE330 Sensors<br/>(CAN / Serial Link)"] --> B["Circular Ring Buffer<br/>(3,600 frames, 10 Hz)"]
        B --> C["Ingestion Validator &<br/>Sensor Quality Gating"]
    end

    subgraph Digital_Twin["Physics-Based Digital Twin"]
        C --> D["RK4 Numerical Solver<br/>(3,809 Hz ODE Engine)"]
        D --> E["Physical State Estimator<br/>(Torque, P-V-T, Burn Rate)"]
        C & E --> F["Innovation Residuals<br/>(Normalized z-scores)"]
    end

    subgraph AI_Diagnostic["Multi-Model AI & Diagnostic Fusion"]
        C & F --> G["Unsupervised Anomaly Scoring<br/>(Autoencoder + Isolation Forest)"]
        G --> H["Fault Classifier Ensemble<br/>(Random Forest, GBDT, MLP)"]
        H --> I["Dempster-Shafer & Bayesian<br/>Evidence Fusion Engine"]
        I --> J["Composite Health Index (EHI)<br/>6-Subsystem Decomposition"]
    end

    subgraph Mission_Engine["Mission Reliability & Decision Support"]
        J & C --> K["Power Margin & Fuel Burn Integrator"]
        K --> L["Return-to-Base (RTB) Advisor<br/>& Risk Contributor Ranker"]
    end

    subgraph GCS_Interface["Ground Control Station & Voice Interface"]
        J & L --> M["FastAPI Gateway & WebSockets<br/>(Port 8000)"]
        M --> N["React 19 GCS Frontend<br/>(Tailwind, TypeScript)"]
        O["Voice Interface (SPECTAR Wake-Word)<br/>2-Phase Safety Commit"] --> M
    end

    subgraph Persistence["Persistence & State"]
        M --> P[("Embedded SQLite<br/>data/spectar.db")]
    end
```

---

### 2. Component Subsystems Architecture

#### 2.1 Physics-Based Digital Twin Engine (`physics/`, `digital_twin/`)
- **Governing Equations:** Integrates thermodynamic state equations for 4-stroke common-rail diesel operation (intake, compression, combustion expansion, exhaust).
- **Rotational Dynamics:** Solves crankshaft rotational moment of inertia:
  $$J_{eng} \frac{d\omega}{dt} = \tau_{ind} - \tau_{fric} - \tau_{prop}$$
- **Numerical Solver:** Runge-Kutta 4th order (RK4) integrator operating at $3,809.5\text{ Hz}$ ($262.5\ \mu\text{s/step}$), which is $380\times$ faster than real-time ($10.0\text{ Hz}$).
- **Residual Generation:** Computes physical innovation residuals $\Delta y = y_{meas} - y_{twin}$ and converts them to normalized $z$-scores against certified Austro AE330 operational envelopes.

#### 2.2 Telemetry Streaming Pipeline (`telemetry/`)
- **Circular Ring Buffer:** Thread-safe lock-free sliding ring buffer holding 3,600 frames (1 hour at $1.0\text{ Hz}$, or 6 minutes at $10.0\text{ Hz}$).
- **Sensor Dropout Watchdog:** Flags any individual channel exceeding $\tau_{stale} = 2.0\text{ s}$ without updates as `STALE`, automatically switching the fusion engine to sensor-quality gating mode.
- **Replay Controller:** Programmatically replays raw or synthetic flight logs with adjustable time acceleration ($0.5\times$ to $10.0\times$).

#### 2.3 Machine Learning & Diagnostic Fusion (`ml/`, `diagnostics/`)
- **Feature Pipeline:** 18-feature engine operational vector combining direct sensor observations, physical residuals, and time-window rollups.
- **Dual Anomaly Detection:** Bottleneck Autoencoder ($18 \to 8 \to 18$) and Isolation Forest ensemble running concurrently.
- **Hierarchical Diagnostic Reasoning:** 5-tier diagnostic taxonomy mapping anomalies to specific physical root causes (cylinder misfire, coolant thermostat lock, common rail pressure leak, turbocharger boost loss).
- **Evidence Combination:** Dempster-Shafer mass assignment combined with Bayesian belief updating, incorporating sensor validity weights to prevent false alarms during electrical dropouts.
- **Composite Health Index (EHI):** Aggregates 6 subsystem health scores into an overarching $0–100$ index with rate-of-change velocity tracking.

#### 2.4 Mission Reliability Evaluator (`mission_reliability/`)
- **Power Margin Surplus:** Computes instantaneous power surplus relative to flight segment demands (climb, dash, on-station loiter).
- **Fuel Reserve Protection:** Integrates mass flow rate against usable fuel, strictly enforcing the mandatory $15.0\text{ L}$ reserve envelope.
- **RTB Decision Advisory:** Provides deterministic Return-to-Base recommendations categorized as `GO`, `ADVISORY`, `CAUTION`, or `ABORT/RTB`.

#### 2.5 Voice Assistant System (`voice_assistant/`)
- **Wake-Word Engine:** Low-latency acoustic pattern detector listening for `SPECTAR`.
- **Deterministic Intent Parser:** Zero external cloud LLM dependencies; maps operator utterances to 8 verified aerospace intents with $> 98\%$ confidence.
- **2-Phase Safety Interlock:** Requires explicit `CONFIRM` acknowledgement before executing any operational state modification.

---

### 3. Data Flow & Telemetry Ingestion Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Sensor as AE330 Sensors
    participant Telemetry as Telemetry Streamer
    participant Twin as RK4 Digital Twin
    participant Diag as Diagnostic Fusion
    participant Mission as Mission Evaluator
    participant GCS as GCS Frontend

    Sensor->>Telemetry: Ingest 10 Hz Telemetry Packet
    Telemetry->>Telemetry: Check CRC & Bounds; Store in Ring Buffer
    Telemetry->>Twin: Forward State Vector (RPM, MAP, Fuel, CHT)
    Twin->>Twin: Step RK4 Integration (262.5 µs)
    Twin->>Diag: Compute Residuals (ΔP, ΔT, ΔTorque)
    Diag->>Diag: Anomaly Scoring & Fault Classification
    Diag->>Diag: Dempster-Shafer Fusion & Calculate EHI (0-100)
    Diag->>Mission: Pass Engine Health & Degradation Rate
    Mission->>Mission: Compute Power Margin & Fuel Reserve
    Mission->>GCS: Push Real-Time Telemetry & Health via WebSocket
    GCS->>GCS: Update Dashboard, Gauges & Twin Schematic
```

---

### 4. Operational Persistence & Database Schema

The platform persists all operational session data into an embedded SQLite database (`data/spectar.db`) configured with Write-Ahead Logging (`WAL`):

- **Data Locality:** Zero external database server overhead; self-contained within the application package.
- **Schema Management:** Self-healing migrations apply automatically on startup (`backend/app/database/connection.py`).
- **Disaster Recovery:** Hot atomic snapshots are created using `scripts/backup_database.py` and restored via `scripts/restore_database.py`.

---

### 5. Architectural Quality Attributes

| Quality Attribute | Architectural Guarantee | Verification Method |
| :--- | :--- | :--- |
| **Real-Time Determinism** | Digital twin solver completes in $262.5\ \mu\text{s}$ ($380\times$ faster than 10 Hz deadline) | Empirical Phase 13 benchmarks |
| **Air-Gap Capability** | 100% local CPU execution; zero external cloud API dependencies | Network sandbox audit |
| **Fault Containment** | Hierarchical exception boundaries in backend; React `ErrorBoundary` in GCS | Automated failure injection tests |
| **Security Hardening** | Parameterized SQL queries; CORS whitelisting; 2-phase voice interlock | Security vulnerability audit |
| **Reproducibility** | Automated pre-flight validator; multi-stage Dockerfile; pinned manifests | Clean-start environment verification |
