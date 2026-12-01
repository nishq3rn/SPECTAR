# PROJECT SPECTAR: PROBLEM UNDERSTANDING & ENGINEERING BLUEPRINT

**Document ID:** SPECTAR-DOC-001  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Engineering Specification / Project Blueprint  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Executive Summary & Official Problem Statement

### 1.1 Official Problem Statement
> **AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero-Piston Engines used in MALE UAVs.**

Medium Altitude Long Endurance (MALE) Unmanned Aerial Vehicles (UAVs) execute critical missions ranging from long-range reconnaissance, border surveillance, and maritime patrol to environmental monitoring and communication relay. These missions routinely demand continuous unrefueled operational endurance from **12 to 36+ hours** at flight altitudes spanning **15,000 to 30,000+ feet**.

The propulsion system—typically a turbocharged, liquid/air-cooled reciprocating internal combustion engine (aero-diesel or high-performance spark ignition)—is the single-point-of-failure critical path for vehicle survival. Piston engine failure over remote terrain or open sea invariably results in loss of aircraft, catastrophic payload damage, or mission abort.

**Project SPECTAR** develops an integrated, physics-informed digital twin platform. It continuously processes real-time telemetry, aligns it against calibrated thermodynamic and dynamic baseline engine models, isolates developing anomalies via residual signature analysis, classifies verified failure modes, projects remaining useful life (RUL), and translates propulsion health directly into operational mission risk and Return-To-Base (RTB) decision support.

---

## 2. Operational Context of Aero-Piston Engines in MALE UAVs

Aero-piston engines operate under severe, non-stationary environmental and duty cycles fundamentally different from automotive or stationary industrial engines:

```
+----------------------------------------------------------------------------------------------------+
|                                    MALE UAV FLIGHT ENVELOPE                                        |
+----------------------------------------------------------------------------------------------------+
|  Altitude: 0 to 30,000+ ft        |  Ambient Pressure (P_amb): 1013 hPa down to 300 hPa            |
|  Airspeed (IAS): 60 to 140 kts    |  Ambient Temperature (T_amb): +45°C (ISA+30) to -55°C (ISA-10) |
|  Mission Duration: 12 to 36 hours |  Engine Duty Cycle: Full power climb -> Extended lean cruise   |
+----------------------------------------------------------------------------------------------------+
```

### 2.1 Environmental Couplings
1. **Air Density Variation:** Atmospheric density drops by over 60% between sea level ($\rho_0 \approx 1.225 \text{ kg/m}^3$) and 25,000 ft ($\rho \approx 0.549 \text{ kg/m}^3$). Maintaining manifold absolute pressure (MAP) requires high turbocharger pressure ratios ($PR > 2.5$), pushing the compressor toward its operational surge margin and rotational speed limits.
2. **Extreme Ambient Temperature Spans:** Cold ambient air at altitude cools cylinder heads and oil coolers excessively unless cowl flaps or thermostat bypass valves operate correctly, while high ambient heat during ground taxi and climb risks thermal runaway and detonation.
3. **Propeller Dynamic Loading:** Variable-pitch constant-speed propellers modulate aerodynamic torque continuously to maintain set RPM. Mechanical loads vary dynamically with airspeed, angle of attack, gusts, and altitude.

### 2.2 Critical Failure Modes in Service
- **Fuel Metering & Injection:** Coking of high-pressure common-rail injectors, fuel pump cavitation, nozzle blockage, or vapor lock.
- **Thermal & Combustion Degradation:** Pre-ignition, detonation, spark/glow plug erosion, exhaust valve seat burning, or cylinder head thermal stress cracking.
- **Lubrication System Loss:** Oil pump relief valve failure, oil dilution, particulate contamination, filter clogging, or bearing boundary friction.
- **Turbocharger & Induction Leaks:** Intercooler fouling, wastegate actuator sticking, boot leakage, or compressor wheel fouling.

---

## 3. The Core Digital Twin Paradigm: Why Thresholds Fail

### 3.1 The Flaw of Static Threshold Monitoring
Conventional engine health monitoring relies on fixed redlines and caution bands (e.g., $CHT > 180^\circ\text{C}$, $OilP < 2.0\text{ bar}$, $RPM > 5800$). In MALE UAV operations, static thresholds are structurally deficient:
1. **Masking by Flight Conditions:** In cold cruise at FL220 (-30°C OAT), an engine with severe cooling degradation or partial injector failure may operate with $CHT = 145^\circ\text{C}$—well below the $180^\circ\text{C}$ redline—yet be operating $35^\circ\text{C}$ hotter than physics predicts for that flight condition.
2. **False Alarms during Transients:** Rapid throttle advancement during go-around or tactical climb creates temporary manifold pressure overshoot and thermal gradients that trip conservative alarms.
3. **Incipient Fault Invisibility:** Micro-leaks, valve recession, or progressive bearing wear produce slow parameter drifts over dozens of flight hours that stay within static bands until catastrophic structural failure occurs.

### 3.2 The SPECTAR Principle: Residual-Based Monitoring
> *"Do not monitor the raw sensor gauge. Monitor the physics residual."*

SPECTAR runs an onboard/ground-station digital twin running a calibrated thermodynamic model in synchronized lock-step with measured telemetry:

$$\Delta \mathbf{y}(t) = \mathbf{y}_{\text{measured}}(t) - \hat{\mathbf{y}}_{\text{physics}}(\mathbf{u}(t), \mathbf{x}_{\text{env}}(t); \boldsymbol{\theta})$$

Where:
- $\mathbf{y}_{\text{measured}}(t)$ is the actual sensor observation vector (MAP, CHT, EGT, Oil Temp, Oil Pressure, Fuel Flow, RPM, Vibration).
- $\hat{\mathbf{y}}_{\text{physics}}$ is the deterministic physics prediction driven by current control inputs $\mathbf{u}(t)$ (throttle, propeller pitch) and ambient conditions $\mathbf{x}_{\text{env}}(t)$ (pressure altitude, OAT, airspeed).
- $\boldsymbol{\theta}$ represents engine baseline parameters.

Under healthy operation, the residual vector $\Delta \mathbf{y}(t)$ is zero-mean Gaussian noise reflecting sensor precision and minor unmodelled turbulence:
$$\mathbb{E}[\Delta \mathbf{y}(t)] = \mathbf{0}, \quad \text{Cov}[\Delta \mathbf{y}(t)] = \boldsymbol{\Sigma}_{\text{nominal}}$$

When a fault emerges, $\Delta \mathbf{y}(t)$ shifts directionally along a deterministic fault signature vector, inflating variance or exhibiting systematic drift long before absolute redlines are breached.

```mermaid
flowchart LR
    subgraph Aircraft Telemetry
        u["Control Inputs (Throttle, Prop)"]
        x["Flight Env (Alt, OAT, Speed)"]
        y["Engine Sensors (CHT, EGT, OilP, FF)"]
    end

    subgraph Physics Digital Twin
        pt["Thermodynamic Engine Model"]
        y_hat["Expected Physical State"]
    end

    subgraph Residual Engine
        diff["Differencing: Residual = y - y_hat"]
        res["Normalized Residuals (z-scores)"]
    end

    subgraph AI Diagnostics
        anom["Anomaly Detection (Isolation / OC-SVM)"]
        diag["Fault Classifier (Signature Matching)"]
        prog["Prognostics (RUL & Risk)"]
    end

    u --> pt
    x --> pt
    pt --> y_hat
    y --> diff
    y_hat --> diff
    diff --> res
    res --> anom
    res --> diag
    diag --> prog
```

---

## 4. Epistemological Separation of Data and AI States

To maintain strict aerospace credibility, Project SPECTAR enforces an uncompromising separation between four distinct tiers of information:

| Data Tier | Definition | Examples | UI Treatment |
|---|---|---|---|
| **Tier 1: Measured Facts** | Verifiable electrical or bus measurements directly from physical sensors. Zero model assumptions. | Raw RPM, CHT thermocouple mV, bus voltage, calibrated fuel flow. | Solid ice-white, explicit sensor units, provenance tag. |
| **Tier 2: Model Estimates** | Deterministic outputs from first-principles physics equations. Traceable to thermodynamic laws. | Volumetric efficiency ($\eta_v$), indicated mean effective pressure (IMEP), compressor power. | Cyan accent, annotated with model version and equations. |
| **Tier 3: Simulated Results** | Data generated via offline flight dynamics or hardware-in-the-loop simulators. | Synthetic fault sweeps, simulated climb profiles, benchmark runs. | Distinct orange/amber badge: `[SIMULATED - SYNTHETIC]`. |
| **Tier 4: Uncertain Predictions** | Statistical, machine-learned inferences, classifications, and prognostic horizons. | Anomaly probability, fault hypothesis ranking, RUL $\pm 95\%$ confidence bounds. | Electric blue with explicit confidence intervals ($\sigma$ bands) and unknown state fallbacks. |

**Rule:** A failure in Tier 4 (e.g., model out of distribution) must NEVER collapse into a default "Healthy" status. It must explicitly report `SYSTEM_STATUS: UNCERTAIN / DEGRADED_INFERENCE`.

---

## 5. Audit & Assessment of Existing Project Environment

A comprehensive forensic audit of the project root directory was conducted prior to blueprint synthesis:

### 5.1 Prototypes Discovered
1. **`AeroTwin-UAV-main`:**
   - *Architecture:* Python 3, FastAPI backend, React 18 frontend with Tailwind CSS, Three.js 3D engine canvas, joblib scikit-learn models (`anomaly_detector.joblib`, `fault_classifier.joblib`, `rul_model.joblib`).
   - *Strength:* Excellent modular FastAPI REST structure, WebSocket streaming framework, comprehensive fleet context, and Return-to-Base (RTB) logic.
   - *Limitation / Flaw:* Self-identified in README as a **"Software-Only Prototype"**. All telemetry was synthesized using an idealized parameter perturbation generator (`generate_dataset.py`). It does not incorporate real flight-test data or ground-truth engine test bench data.
2. **`rq-4-dragonfly-main`:**
   - *Architecture:* High-performance Rust workspace (`twin-core`, `dragonfly-core`, `dragonfly-sim`, `prognostics`, `dronecan-ice`, `engine-model`) paired with React 19 / TypeScript / Vite UI.
   - *Target Engine:* Austro Engine E4P (AE330) 180 hp heavy-fuel aero-diesel.
   - *Strength:* First-principles thermodynamic model calibrated to EASA certification curves, 22-channel residual signature matrix, high mathematical rigor.
   - *Limitation:* Rust toolchain requirements for compilation and separate site/UI pipelines need unified integration for seamless deployment.

### 5.2 Workspace Root Artifacts
- **`engine_dataset.csv` (9,060 rows, 17 channels):** Pre-assembled dataset spanning 8 flight phases (start, idle, taxi, takeoff, climb, cruise, descent, shutdown) and 5 fault scenarios.
- **`engine_residual_features.csv` (9,060 rows, 82 channels):** Physics residuals, rolling statistics, persistence counters, and rate-of-change metrics.
- **`engine_health_results.csv` (9,060 rows, 112 channels):** Full diagnostic dataset with ML anomaly scores, status levels, health indices, and fault categories.
- **Scenario Telemetry Files (`telemetry_normal.csv`, `telemetry_misfire.csv`, etc.):** 1,510 rows per run at 1 Hz resolution.
- **`EASA TCDS E200 issue 12.pdf`:** Official EASA Type-Certificate Data Sheet for Austro Engine E4 series (E4-A, E4-B, E4-C, E4P / AE300 / AE330).
- **`processes-12-01902.pdf`:** Research publication on cross-domain vibration fault diagnosis in piston aero engines (MDPI Processes 2024).
- **`aero piston.pdf`:** Research publication on IC engine journal bearing vibration under diverse climatic/operating conditions (Data in Brief 2025).

### 5.3 Seven Real Datasets Identified in Workspace
1. **NGAFID Aviation Maintenance Dataset (`all_flights`):** 28,935 flight records with 401 high-density parquet flights recording CHT1-4, EGT1-4, OilT, OilP, RPM, FFlow, with real maintenance labels (intake leaks, compression issues, stuck valves).
2. **LiU-ICE Engine Test Bench Dataset (`trainingdata`, `testdata`):** 44 train and 17 test runs on engine dynamometer with intercooler pressures/temperatures, manifold pressure, air mass flow, speed, throttle, wastegate, and calibrated sensor gain faults / manifold leaks.
3. **EngineFaultDB (`EngineFaultDB-main`):** 55,999 records from C14NE spark ignition engine with MAP, TPS, power, emissions, and 4 laboratory fault classes.
4. **Marine Engine Fault Dataset (`Marine_Engine_Fault_Data`):** 70 channels of in-cylinder pressure, exhaust temp, and cooling parameters under air cooler fouling, filter clogging, and injector coking.
5. **ALFA UAV Dataset (`ALFA dataset`):** 47 autonomous fixed-wing UAV flights recording flight dynamics, engine failures, and emergency trajectories.
6. **3500-DEFault Dataset (`Diesel Engine Faults Features Dataset`):** Acoustic and vibration feature matrices at 2500 RPM across 4 SNR noise levels.
7. **NASA C-MAPSS Dataset (`C-MAPSS-main`, `6. Turbofan...`):** Standard run-to-failure degradation trajectories for prognostic and RUL benchmarking.

---

## 6. Project SPECTAR System Boundaries & Identity

SPECTAR unites the physics-based rigor of `rq-4-dragonfly` with the end-to-end full-stack capabilities of `AeroTwin-UAV`, grounded in the real-world flight evidence of NGAFID and the test-bench validation of LiU-ICE.

```mermaid
graph TD
    subgraph Evidence Sources
        NGAFID["NGAFID Real Aviation Flights (all_flights)"]
        LIU["LiU-ICE Engine Test Bench (training/test)"]
        EFDB["EngineFaultDB Automotive Lab Data"]
        MAR["Marine Diesel Fault Data"]
        EASA["EASA TCDS E.200 (Austro AE330 Specifications)"]
    end

    subgraph Project SPECTAR Core
        DT["Physics-Based Digital Twin (Austro AE330 Thermodynamic Model)"]
        RES["Source-Aware Residual Feature Engine"]
        ML["AI Diagnostic & Prognostic Ensemble"]
        REL["Mission Reliability & RTB Decision Engine"]
    end

    subgraph Operational Interfaces
        GCS["Aerospace Ground Control Station (GCS) UI"]
        API["FastAPI REST & WebSocket Backend"]
        VOICE["SPECTAR Voice Assistant"]
    end

    NGAFID --> RES
    LIU --> RES
    EFDB --> RES
    MAR --> RES
    EASA --> DT
    DT --> RES
    RES --> ML
    ML --> REL
    REL --> API
    API --> GCS
    API --> VOICE
```

---

## 7. Non-Negotiable Operational Principles
1. **Source Provenance:** Every row of data processed by SPECTAR must retain metadata: `source_dataset`, `engine_type`, `fidelity_level`, `units`, and `label_provenance`.
2. **Deterministic Fallbacks:** When sensor telemetry is degraded or missing, the digital twin switches to deterministic physics-safe estimates while raising immediate data quality flags.
3. **Traceability:** Model predictions must provide feature attribution (which residuals caused the anomaly score) rather than opaque black-box indices.
4. **No Unsupported Claims:** Predictive horizons and reliability metrics must be accompanied by explicit epistemic and aleatoric uncertainty bounds.
