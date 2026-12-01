# Project SPECTAR — Label Quality, Ground Truth & Prediction Feasibility Audit
**Document ID:** `SPEC-DOC-025`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Machine Learning Ground Truth & Feasibility Assessment  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Epistemological Ground Truth Distinctions

In aerospace predictive maintenance, confusing an **unplanned maintenance log entry** with an **active in-flight catastrophic engine failure** leads to severe model failure and false alarms.

Project **SPECTAR** enforces strict semantic distinctions between seven operational and diagnostic states:

```text
+--------------------+-----------------------------------------------------------------------------------------+
| Diagnostic Concept | Rigorous Aerospace Definition                                                           |
+--------------------+-----------------------------------------------------------------------------------------+
| Healthy (Nominal)  | Operation entirely within certified flight manual limits and expected physical models. |
| Abnormal Operation | Statistically significant deviation from physics baseline without confirmed failure.   |
| Confirmed Fault    | Documented physical degradation (e.g. 4mm manifold leak, clogged injector nozzle).     |
| Sensor Malfunction | Sensor transducer drift, scaling error, or open circuit without mechanical degradation. |
| Maintenance Event  | Logbook entry indicating a component was inspected, repaired, or replaced post-flight.  |
| Fault Progression  | Measurable time-dependent degradation of an engine parameter over minutes or hours.     |
| Run-to-Failure     | Continuous operation of a component through irreversible degradation to total seizure.  |
+--------------------+-----------------------------------------------------------------------------------------+
```

---

## 2. Dataset-by-Dataset Label Quality Audit

### 2.1 NGAFID Aviation Maintenance Dataset (`all_flights/`)
- **Target Label Source:** `flight_header.csv` (`label`, `before_after`, `date_diff`).
- **Generation Mechanism:** Ground maintenance logbook entry matched to aircraft serial numbers and flight dates by university researchers.
- **Granularity:** Flight-level categorical string.
- **Temporal Precision:** **COARSE (Days).** Contains **zero** in-flight fault onset timestamps.
- **Critical Audit Finding:**
  - An entire flight marked `before` and `intake gasket leak/damage` represents a flight that occurred in the days prior to a recorded maintenance log.
  - The intake gasket leak did **not** necessarily commence at take-off, nor did it necessarily cause an engine shutdown during that flight.
  - Interpreting this label as a millisecond ground truth for supervised in-flight fault classification would constitute severe **target contamination**.
- **Appropriate Role in SPECTAR:**
  - Establish healthy operating envelope baselines using flights tagged `after` maintenance (10,291 flights).
  - Train multi-flight degradation anomaly detectors using the progression of thermal residuals across consecutive flights leading up to maintenance (`date_diff`).

---

### 2.2 LiU-ICE Engine Fault Benchmark (`trainingdata/`, `testdata/`)
- **Target Label Source:** Deterministic filename encoding and `wltp_fault_time.txt`.
- **Generation Mechanism:** Controlled physical fault introduction on a dynamometer test bench (calibrated valve opening for air leaks, electronic potentiometer adjustment for sensor gain).
- **Granularity:** Exact binary / multiclass target with microsecond onset timestamps.
- **Temporal Precision:** **EXACT (Milliseconds).** `wltp_fault_time.txt` specifies the exact second (e.g., $t = 118.50$ s for `wltp_fiml_4mm.csv`).
- **Appropriate Role in SPECTAR:**
  - **Gold-Standard Bench Ground Truth** for intake manifold leak classification and sensor gain fault detection.
  - Directly supports instantaneous fault onset detection ($t_{\text{onset}}$).

---

### 2.3 EngineFaultDB (`EngineFaultDB-main/`)
- **Target Label Source:** Categorical integer column `Fault` (values 0, 1, 2, 3).
- **Generation Mechanism:** Laboratory bench testing with intentionally induced spark plug misfire (disconnected lead), intake air-fuel imbalance, and degraded throttle position sensor.
- **Granularity:** 4-class multiclass integer.
- **Temporal Precision:** **STATIC / NON-TEMPORAL.** The dataset consists of steady-state test points without monotonic timestamps.
- **Appropriate Role in SPECTAR:**
  - High-accuracy training of steady-state multiclass tabular classifiers (misfire vs vacuum leak vs sensor degradation).
  - Cannot support temporal time-series forecasting or fault progression.

---

### 2.4 Marine Engine Fault Dataset (`Marine_Engine_Fault_Data/`)
- **Target Label Source:** Folder-level scenario partitioning and `dataset_index.csv`.
- **Generation Mechanism:** Physical component modification (fouling plates installed on air cooler, nozzle orifice restriction, cooling pump restriction) across 4 engine load levels (40%, 60%, 75%, 85%).
- **Granularity:** Multiclass component fault + severity level (discrete load percentages).
- **Temporal Precision:** **MODERATE.** Each file contains a baseline segment followed by continuous anomalous operation.
- **Appropriate Role in SPECTAR:**
  - Calibration of compression-ignition fault physics (injector coking and intercooler heat transfer fouling).
  - Supports multi-severity degradation tracking across discrete engine power bands.

---

### 2.5 ALFA Autonomous UAV Failure Dataset (`ALFA dataset/`)
- **Target Label Source:** `failure_status-engines.csv` (`field.data`).
- **Generation Mechanism:** In-flight software-commanded engine cutoff and control surface locking during autonomous flight.
- **Granularity:** Binary failure flag with millisecond onset.
- **Temporal Precision:** **EXACT (Nanoseconds).** `failure_status-engines.csv` records the exact epoch nanosecond when motor power was cut.
- **Appropriate Role in SPECTAR:**
  - Validates **Return-To-Base (RTB) glide trajectory reachability** and autonomous emergency reaction algorithms.
  - Strictly an aircraft-level flight dynamics label, not an internal combustion diagnostic label.

---

### 2.6 NASA C-MAPSS Turbofan Degradation (`train_FD001.txt`)
- **Target Label Source:** Flight cycle counter (`col_1`) and `RUL_FD00x.txt`.
- **Generation Mechanism:** Numerical physics simulation of turbofan blade wear and compressor fouling ending in catastrophic stall / failure.
- **Granularity:** Continuous Remaining Useful Life ($RUL \in [0, N_{\max}]$ cycles).
- **Temporal Precision:** **EXACT (Flight Cycles).** Complete trajectory from pristine unit ($RUL = 200+$) to catastrophic failure ($RUL = 0$).
- **Appropriate Role in SPECTAR:**
  - **Prognostic Methodology Benchmark:** Validates temporal sequence models (LSTM, Transformers) and Weibull survival hazard functions.
  - Methodological ground truth, clearly isolated from physical aero-piston thermodynamics.

---

## 3. Comprehensive Prediction Feasibility Matrix

```
+--------------------------+-----------------------+-------------------------+----------------------+----------------------+----------------------+----------------------+
| Dataset Identifier       | 1. Anomaly Detection  | 2. Fault Classification | 3. Fault Onset Det.  | 4. Fault Progression | 5. RUL Estimation    | 6. Mission Reliab.   |
+--------------------------+-----------------------+-------------------------+----------------------+----------------------+----------------------+----------------------+
| ngafid_fleet             | DIRECTLY_SUPPORTED    | PARTIALLY_SUPPORTED     | NOT_SUPPORTED        | PARTIALLY_SUPPORTED  | NOT_SUPPORTED        | PARTIALLY_SUPPORTED  |
| liu_ice                  | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | DIRECTLY_SUPPORTED   | PARTIALLY_SUPPORTED  | NOT_SUPPORTED        | NOT_SUPPORTED        |
| engine_fault_db          | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | NOT_SUPPORTED        | NOT_SUPPORTED        | NOT_SUPPORTED        | NOT_SUPPORTED        |
| marine_engine            | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | PARTIALLY_SUPPORTED  | DIRECTLY_SUPPORTED   | PARTIALLY_SUPPORTED  | NOT_SUPPORTED        |
| alfa_uav                 | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | DIRECTLY_SUPPORTED   | PARTIALLY_SUPPORTED  | NOT_SUPPORTED        | DIRECTLY_SUPPORTED   |
| 3500_default             | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | NOT_SUPPORTED        | NOT_SUPPORTED        | NOT_SUPPORTED        | NOT_SUPPORTED        |
| nasa_cmapss              | DIRECTLY_SUPPORTED    | PARTIALLY_SUPPORTED     | DIRECTLY_SUPPORTED   | DIRECTLY_SUPPORTED   | DIRECTLY_SUPPORTED   | METHODOLOGICALLY_SUP |
| root_engine_dataset      | DIRECTLY_SUPPORTED    | DIRECTLY_SUPPORTED      | DIRECTLY_SUPPORTED   | DIRECTLY_SUPPORTED   | PARTIALLY_SUPPORTED  | DIRECTLY_SUPPORTED   |
+--------------------------+-----------------------+-------------------------+----------------------+----------------------+----------------------+----------------------+
```

---

## 4. Key Engineering Conclusions

1. **RUL Feasibility:** Real aviation and test-bench datasets do **not** support true run-to-failure RUL estimation because engines are taken off-line for preventative maintenance before catastrophic failure occurs. RUL algorithms must be benchmarked on NASA C-MAPSS and transferred to the aero-piston digital twin using calibrated parametric degradation equations.
2. **Onset Feasibility:** Instantaneous fault onset detection is supported by LiU-ICE (`wltp_fault_time.txt`) and ALFA UAV (`failure_status-engines.csv`), but **not** by NGAFID.
3. **Classification Feasibility:** Fault classification is fully feasible by deploying modular sub-classifiers: LiU-ICE for intake leaks and boost faults, EngineFaultDB for misfire and air-fuel ratio deviations, and Marine Diesel for injector nozzle clogging.
