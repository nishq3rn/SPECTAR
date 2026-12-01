# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 6 AI Task Feasibility, Scientific Evidence Audit & Task Matrix
**Document ID:** `SPEC-DOC-066`  
**Classification:** Applied AI & Aerospace Predictive Maintenance Specification  
**Subsystem:** Machine Learning Architecture (`ml/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Scientific Feasibility Principles

In predictive maintenance and health monitoring for critical aviation systems, an artificial intelligence model must never be trained merely because data exists in a CSV file or because an algorithm runs without throwing exceptions. Every model must be justified by:
1. **Physical Domain Compatibility:** The thermodynamic, aerodynamic, and mechanical dynamics of the training data must match the target propulsion system.
2. **Label Provenance & Verification:** Target fault labels must originate from calibrated physical injection, verified maintenance teardown logs, or known sensor failure modes, rather than arbitrary heuristic clustering.
3. **Independent Group Separation:** Group-aware partitions (by flight, scenario, or engine unit) must be strictly enforced to prevent adjacent time-series correlation leakage.
4. **Honest Capability Boundaries:** If a task cannot be supported by empirical evidence, it must be documented as `UNSUPPORTED` or `EXPLORATORY_ONLY` rather than fabricating an ungrounded result.

This document establishes the **AI Task Feasibility Matrix** across all audited datasets and candidate task families for Project SPECTAR.

---

### 2. Candidate AI Task Definitions & Required Evidence

| AI Task Family | Target Capability | Minimum Required Evidence for Full Support |
| :--- | :--- | :--- |
| **Task A: Engine-Behaviour Anomaly Detection** | Identify operating windows differing significantly from nominal flight baseline without requiring fault labels. | Valid nominal baseline operational profiles across flight regimes (climb, cruise, descent) and distinct out-of-family flight holdouts. |
| **Task B: Multi-Class Fault Classification** | Classify root-cause mechanical and thermodynamic failure modes (e.g., injector coking, turbo leak). | Discrete, verified fault labels with multiple independent engine runs or flight scenarios per fault class. |
| **Task C: Sensor-Fault Detection & Disambiguation** | Distinguish instrumentation failures (drift, freeze, dropout) from actual engine plant damage. | Concurrent physical engine measurements with parallel transducer failure records or dual-residual observer comparisons. |
| **Task D: Engine-Health Assessment** | Produce an interpretable Composite Health Index (CHI) reflecting overall powerplant degradation. | Mathematical aggregation of validated observer residuals, operational limit margins, and multi-cylinder parity. |
| **Task E: Degradation & RUL Estimation** | Forecast remaining operating hours/cycles before component retirement or functional failure. | Longitudinal run-to-failure degradation trajectories with documented failure criteria across multiple independent units. |
| **Task F: Synthetic-Scenario Recognition** | Classify known simulated physics profiles within the digital twin simulator. | Verified digital twin simulation scenarios with calibrated parameters (evaluated as synthetic testing only). |

---

### 3. Comprehensive Dataset-to-Task Feasibility Matrix

The formal audit matrix evaluating all 8 available datasets across the 6 task families is summarized below (persisted in [ai_task_feasibility_matrix.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/ai_task_feasibility_matrix.csv)):

```
+---------------------------------------------------------------------------------------------------------------------------+
|                                  SPECTAR DATASET-TO-TASK SCIENTIFIC FEASIBILITY MATRIX                                     |
+----------------------+--------------------+--------------------+--------------------+--------------------+----------------+
| Dataset ID           | Domain             | Task A (Anomaly)   | Task B (Diagnosis) | Task C (Sensor)    | Task E (RUL)   |
+----------------------+--------------------+--------------------+--------------------+--------------------+----------------+
| synthetic_ae330      | Aero-Piston MVEM   | SUPPORTED          | SUPPORTED          | SUPPORTED          | CONDITIONALLY  |
| root_engine_dataset  | Piston Engine      | SUPPORTED          | SUPPORTED          | EXPLORATORY_ONLY   | UNSUPPORTED    |
| ngafid_fleet         | General Aviation   | SUPPORTED          | UNSUPPORTED        | CONDITIONALLY      | UNSUPPORTED    |
| liu_ice              | Testbench Gasoline | EXPLORATORY_ONLY   | UNSUPPORTED        | UNSUPPORTED        | UNSUPPORTED    |
| engine_fault_db      | Automotive Piston  | EXPLORATORY_ONLY   | EXPLORATORY_ONLY   | UNSUPPORTED        | UNSUPPORTED    |
| marine_engine        | Marine Propulsion  | UNSUPPORTED (FIRE) | UNSUPPORTED (FIRE) | UNSUPPORTED (FIRE) | UNSUPPORTED    |
| nasa_cmapss          | Turbofan Turbine   | UNSUPPORTED        | UNSUPPORTED        | UNSUPPORTED        | EXPLORATORY*   |
| alfa_electric_uav    | Electric Fixed-Wing| UNSUPPORTED (ELEC) | UNSUPPORTED (ELEC) | UNSUPPORTED (ELEC) | UNSUPPORTED    |
+----------------------+--------------------+--------------------+--------------------+--------------------+----------------+
* NASA C-MAPSS is used strictly for run-to-failure algorithmic methodology prototyping; not aero-piston validation.
(FIRE) = Blocked by domain firewall. (ELEC) = Electric propulsion physically incompatible with aero-diesel twin.
```

---

### 4. Forensic Dataset Findings & Engineering Decisions

#### 4.1 Austro AE330 Synthetic Simulation (`synthetic_ae330`)
- **Domain:** Austro Engine E4P / AE330 common-rail turbocharged aero-diesel engine (EASA TCDS E.200 Issue 12).
- **Available Evidence:** 17,200 continuous simulated telemetry samples across 9 curated scenarios (`SCEN_01` to `SCEN_09`), with 102 channels per record.
- **Feasibility Verdict:**
  - **Task A (Anomaly):** **SUPPORTED**. High-fidelity nominal cruise scenarios (`SCEN_01`, `SCEN_02`, `SCEN_03`) provide pristine baseline distributions.
  - **Task B (Fault Diagnosis):** **SUPPORTED**. 6 physically injected fault scenarios with explicit fault mechanisms (injector coking, radiator fouling, intake leak, oil pump loss, governor hunting).
  - **Task C (Sensor Disambiguation):** **SUPPORTED**. Explicit comparison between true ground truth states (`_gt`) and transducer failure scenarios (`SCEN_07` EGT sensor drift).
  - **Task D (Health Assessment):** **SUPPORTED**. Complete Austro AE330 observer residuals and certified operational limit margins.
  - **Task E (RUL Prognostics):** **CONDITIONALLY SUPPORTED**. Progressive degradation models are present, but lack 1,000+ hour real-world fatigue histories.

#### 4.2 NGAFID Fleet Monitoring (`ngafid_fleet`)
- **Domain:** General Aviation (FAA FOQA fleet monitoring, Cirrus SR20/SR22).
- **Available Evidence:** 896,575 real-world in-flight records across 16 multi-hour flights.
- **Feasibility Verdict:**
  - **Task A (Anomaly):** **SUPPORTED**. Extremely valuable for unsupervised operational envelope estimation, multi-cylinder head temperature distribution modeling, and out-of-family flight detection.
  - **Task B (Fault Diagnosis):** **UNSUPPORTED**. The dataset is entirely unlabeled operational telemetry. No ground truth teardown or fault records exist. Fabricating fault labels on this data would violate engineering ethics.
  - **Task E (RUL Prognostics):** **UNSUPPORTED**. Routine operational flights do not contain run-to-failure progressions.

#### 4.3 Root Engine Dataset (`root_engine_dataset`)
- **Domain:** Piston Engine Testbed Telemetry.
- **Available Evidence:** 10,000 processed samples with vibration, thermal, and oil pressure measurements.
- **Feasibility Verdict:**
  - **Task A (Anomaly):** **SUPPORTED**. Clear nominal baseline and verified vibration/pressure anomalies.
  - **Task B (Fault Diagnosis):** **SUPPORTED**. Coarse multi-class labels (`NOMINAL`, `HIGH_VIBRATION`, `LOW_OIL_PRESSURE`).

#### 4.4 NASA C-MAPSS (`nasa_cmapss`)
- **Domain:** Commercial Turbofan Gas Turbine (NASA Ames Prognostics Center).
- **Available Evidence:** 20,631 records across 100 run-to-failure turbofan engines.
- **Feasibility Verdict:**
  - **Task E (RUL Prognostics):** **EXPLORATORY PROXY METHODOLOGY STUDY ONLY**.
  - **Scientific Constraint:** Gas turbine thermodynamic cycle physics (turbofan Brayton cycle) differ substantially from aero-piston reciprocal cycles (AE330 Sabathé/Diesel cycle). C-MAPSS is utilized solely to prove that the SPECTAR RUL pipeline, piecewise linear regressor, and evaluation metrics operate correctly on run-to-failure data. It is **never** presented as validated aero-piston RUL performance.

#### 4.5 Incompatible Datasets (`marine_engine`, `alfa_electric_uav`)
- **Marine Diesel:** Stationary high-speed marine engine operating at $600\,\text{RPM}$ with raw sea-water cooling. Rigidly blocked by the domain firewall.
- **ALFA Electric UAV:** Electric battery and brushless motor telemetry. Completely lacks thermodynamic cycle, combustion, fuel flow, and lubrication physics. Marked `UNSUPPORTED`.

---

### 5. Phase 6 AI Implementation Scope

Based on this rigorous audit, Phase 6 executes model development for the following verified scope:
1. **Task A (Anomaly Detection):** Baseline (Statistical Z-Score / Mahalanobis) vs Advanced (Isolation Forest, One-Class SVM, Deep Vectorized Autoencoder) trained on nominal flight baselines.
2. **Task B (Fault Classification):** Baseline (Logistic Regression, Decision Tree) vs Advanced (Random Forest, Gradient Boosted Trees, Multi-Layer Perceptron) on multi-class aero-piston fault scenarios.
3. **Task C (Sensor vs Plant Disambiguation):** Dual-residual observer comparison and multi-class origin classifier (`PHYSICAL_PLANT_FAULT` vs `SENSOR_FAULT` vs `NOMINAL`).
4. **Task D (Engine Health Assessment):** Deterministic Composite Health Index (CHI) formulated from verified observer residuals, vibration energy, thermal dispersion, and certified limit margins.
5. **Task E (RUL Prognostics):** Piecewise linear degradation regression on run-to-failure benchmark data, accompanied by an explicit engineering limitations report.
6. **Task F (Synthetic Scenario Recognition):** Scenario identification within the digital twin simulator, strictly documented as synthetic testing.
