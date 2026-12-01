# Project SPECTAR — Dataset-to-Capability Mapping & Architecture Matrix
**Document ID:** `SPEC-DOC-028`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** System Engineering & Functional Architecture Alignment  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Traceable Architecture Alignment

To guarantee that the machine learning models, physics twin, and telemetry services of Project **SPECTAR** are built on validated evidence rather than unfounded assumptions, this document formally maps each functional capability to its supporting empirical datasets.

```
+----------------------------------------------------------------------------------------------------------------------------------+
|                                          SPECTAR CAPABILITY-TO-DATASET MAPPING                                                   |
+--------------------------+-----------------------+------------------------+-------------------+--------------------+-------------+
| SPECTAR Capability       | Target Engine Subsys  | Primary Dataset Source | Evidence Type     | Critical Limitation| Feasibility |
+--------------------------+-----------------------+------------------------+-------------------+--------------------+-------------+
| Telemetry Ingestion      | Entire Propulsion Sys | NGAFID & Root Scenarios| Real Flight / Replay| 1 Hz sampling      | FEASIBLE    |
| Healthy Baseline Model   | Thermal & Lubrication | NGAFID (Nominal Sorties| Real Flight Ops   | Avgas air-cooled   | FEASIBLE    |
| Multi-Condition Anomaly  | Intake & Combustion   | LiU-ICE & NGAFID       | Bench & Flight    | Lacks high altitude| FEASIBLE    |
| Fault Classification     | Multi-Subsystem Class | LiU-ICE / EFDB / Marine| Test Bench Ground | Non-aviation bench | FEASIBLE    |
| Fault Progression        | Injector & Air Cooler | Marine & NGAFID History| Multi-stage Bench | Coarse flight steps| PARTIAL     |
| RUL Prognostics          | Component Degradation | NASA C-MAPSS (FD001)   | Jet Turbofan Sim  | Non-piston physics | METHODOLOGY |
| Digital Twin MVEM Core   | Austro AE330 Physics  | LiU-ICE & AE330 Spec   | Bench & EASA TCDS | Needs MVEM solver  | FEASIBLE    |
| Mission Reliability/RTB  | Flight Envelope Safety| ALFA UAV Failure Logs  | Real UAV Flights  | Electric airframe  | FEASIBLE    |
+--------------------------+-----------------------+------------------------+-------------------+--------------------+-------------+
```

---

## 2. Detailed Capability Breakdown & Evidentiary Bridge

### 2.1 Module 1: Real-Time Telemetry Ingestion (Phase 8 Target)
- **Functional Responsibility:** Ingest 1–10 Hz multi-channel telemetry streams via WebSocket, perform range sanity gating, compute rolling metrics, and push into circular ring buffers.
- **Supporting Datasets:**
  - `ngafid_fleet`: 401 individual Parquet flight logs providing realistic real-world general aviation time series with authentic sensor noise, turbulence transients, and climb/cruise/descent transitions.
  - `root_engine_dataset`: 6 calibrated Austro AE330 1.0 Hz replay streams (`telemetry_normal.csv`, `telemetry_misfire.csv`, etc.) for deterministic local testing.
- **Evidence Status:** **DIRECTLY SUPPORTED**.

---

### 2.2 Module 2: Healthy Operating Behaviour Baseline (Phase 4 Target)
- **Functional Responsibility:** Establish baseline expected values for EGT, CHT, oil temperature, oil pressure, and fuel flow as functions of engine speed ($N$), throttle demand ($\alpha$), pressure altitude ($h$), and ambient temperature ($T_{\text{amb}}$).
- **Supporting Datasets:**
  - `ngafid_fleet`: Over 10,000 nominal flight sorties tagged `after` maintenance, providing empirical operating distributions across seasons and altitudes.
  - `liu_ice`: Baseline clean runs (`ftp75city2_NF.csv`, `wltp_NF_2.csv`) establishing nominal turbocharger boost and intake manifold pressures.
- **Evidence Status:** **DIRECTLY SUPPORTED**.

---

### 2.3 Module 3: Multi-Condition Anomaly Detection (Phase 4 Target)
- **Functional Responsibility:** Compute real-time Mahalanobis distances and autoencoder reconstruction errors on residual feature vectors ($\Delta = y_{\text{measured}} - \hat{y}_{\text{baseline}}$), flagging statistical anomalies before catastrophic failure.
- **Supporting Datasets:**
  - `ngafid_fleet`: Real multi-cylinder thermal dispersion excursions ($\Delta \text{CHT}$, $\Delta \text{EGT}$).
  - `liu_ice`: Calibrated manifold leaks (`fiml_4mm`, `fiml_6mm`) and sensor calibration drift (`f_pic_*`, `f_pim_*`, `f_waf_*`).
  - `engine_fault_db`: Exhaust lambda imbalances ($\lambda > 1.15$) and misfire excursions.
- **Evidence Status:** **DIRECTLY SUPPORTED**.

---

### 2.4 Module 4: Supervised Fault Classification (Phase 4 Target)
- **Functional Responsibility:** Classify anomalous engine states into specific root-cause categories with epistemic confidence bounds:
  - Subsystem A: Intake Manifold & Turbocharger Leak (supported by `liu_ice`)
  - Subsystem B: Ignition Misfire & Fuel-Air Imbalance (supported by `engine_fault_db`)
  - Subsystem C: Fuel Injector Coking & Air Cooler Fouling (supported by `marine_engine`)
- **Evidence Status:** **DIRECTLY SUPPORTED (via Modular Sub-Classifiers)**.
- *Strict Rule:* Sub-classifiers are trained independently on their respective bench datasets and orchestrated via an ensemble gating network; raw data is never pooled indiscriminately.

---

### 2.5 Module 5: Fault Progression & Degradation Forecasting (Phase 9 Target)
- **Functional Responsibility:** Track time-dependent progression of a developing fault over hours and estimate rate of degradation ($d\Delta/dt$).
- **Supporting Datasets:**
  - `marine_engine`: Discrete load fouling stages (40%, 60%, 75%, 85%) across hours of continuous running.
  - `ngafid_fleet`: Multi-flight chronological log history (`date_diff` intervals leading up to maintenance).
- **Evidence Status:** **PARTIALLY SUPPORTED**. Long-term continuous wear requires calibrated physics degradation equations in Phase 3.

---

### 2.6 Module 6: Remaining Useful Life (RUL) Estimation (Phase 9 Target)
- **Functional Responsibility:** Estimate remaining flight hours before component exceedance or mandatory servicing.
- **Supporting Datasets:**
  - `nasa_cmapss`: Gold-standard benchmark for run-to-failure prognostics (FD001–FD004).
- **Evidence Status:** **METHODOLOGICALLY SUPPORTED**.
- *Methodological Rule:* C-MAPSS is used strictly to prove and benchmark temporal prognostic algorithms (Weibull hazard models, LSTMs, Transformers). The algorithms will be applied to simulated aero-piston degradation curves generated in Phase 3.

---

### 2.7 Module 7: Digital Twin Thermodynamic Core (Phase 7 Target)
- **Functional Responsibility:** 0D/1D Mean Value Engine Model (MVEM) simulating Austro AE330 thermodynamics (manifold filling, turbocharger boost ratio, intercooler heat rejection, and fuel mass per cycle).
- **Supporting Datasets:**
  - `EASA TCDS E.200 Issue 12`: Certified baseline specifications (132 kW, 3,880 RPM, 1.991 L, 4 cylinders).
  - `liu_ice`: Calibrated empirical equations for compressor map, intercooler pressure drop, and manifold filling.
- **Evidence Status:** **DIRECTLY SUPPORTED**.

---

### 2.8 Module 8: Mission Reliability & Return-To-Base (RTB) Evaluator (Phase 10 Target)
- **Functional Responsibility:** Evaluate current engine health state against planned MALE UAV flight mission profile (climb, loiter, dash, descent); calculate emergency glide cone reachability and recommend probabilistic Return-To-Base (RTB) actions.
- **Supporting Datasets:**
  - `alfa_uav`: 47 autonomous fixed-wing UAV flight sequences with genuine in-flight propulsion power losses, descent pitch adjustments, airspeed decay, and autonomous emergency trajectories.
- **Evidence Status:** **DIRECTLY SUPPORTED**. Validates aircraft-level glide aerodynamics, energy decay, and autonomous emergency reaction matrices.
