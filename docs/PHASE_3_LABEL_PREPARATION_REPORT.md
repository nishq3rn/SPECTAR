# Project SPECTAR — Target Label Preparation and Taxonomy Report
**Document ID:** `SPEC-DOC-038`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Diagnostic Taxonomy & Ground Truth Harmonisation  
**Revision:** `1.0.0`  
**Author:** Aero-Piston Systems Diagnostics Specialist  
**Date:** `2026-11-16`  
**Status:** `AUDITED & VERIFIED`

---

## 1. Executive Summary

Supervised and semi-supervised machine learning models in Project SPECTAR address three distinct operational objectives:
1. **Binary Anomaly Detection:** Real-time determination of whether the engine is operating in a certified nominal envelope or exhibiting abnormal behavior.
2. **Multiclass Fault Identification & Isolation:** Pinpointing the specific component or subsystem undergoing failure (e.g., ignition, fuel delivery, cooling, turbocharging).
3. **Prognostics & Remaining Useful Life (RUL) Estimation:** Predicting remaining operational cycles or flight hours before critical parameter exceedance.

Raw datasets exhibit fragmented, non-standardized labeling: some use numerical codes (e.g. 0 to 3), others embed failure modes into filenames, and others provide discrete run-to-failure cycle sequences.

This report establishes the unified SPECTAR diagnostic taxonomy, documents dataset-specific target derivations, and certifies that raw label provenance is 100% preserved in the `raw_label` column.

---

## 2. Unified SPECTAR Diagnostic Taxonomy

Project SPECTAR unifies all failure modes across the audited datasets into a hierarchical aerospace fault classification hierarchy:

```
                                      [ENGINE OPERATIONAL STATE]
                                                  |
                    +-----------------------------+-----------------------------+
                    |                                                           |
             [0: NOMINAL]                                                [1: ANOMALY]
                    |                                                           |
          - NOMINAL_CRUISE                               +----------------------+----------------------+
          - NOMINAL_FLIGHT                               |                      |                      |
          - NORMAL_AGING                                 v                      v                      v
                                                  [COMBUSTION & MIX]    [THERMAL & COOLING]   [AIR & TURBOCHARGER]
                                                  - RICH_MIXTURE        - COOLANT_LEAK        - INTAKE_MANIFOLD_LEAK
                                                  - LEAN_MIXTURE        - OVERHEATING         - TURBINE_DEGRADATION
                                                  - IGNITION_MISFIRE    - COOLER_FOULING      - AIR_FILTER_CLOGGING
                                                  - LOW_VOLT_IGNITION   - LOW_OIL_PRESSURE    - WASTEGATE_STUCK
```

---

## 3. Dataset-by-Dataset Target Formulation

### 3.1. Austro AE330 Root Dataset (`root_engine_dataset`)
- **Raw Label Channel:** `fault_type`
- **Binary Mapping:**
  - `normal` -> `is_anomaly = 0`, `fault_category = "NOMINAL"`
  - `high_vibration`, `low_oil_pressure`, `misfire`, `overheating` -> `is_anomaly = 1`, `fault_category = raw_label`

### 3.2. LiU-ICE Engine Bench (`liu_ice`)
- **Raw Label Source:** Synchronized timestamps in `trainingdata/wltp_fault_time.txt` combined with cycle filename prefixes.
- **Formulation:**
  - For $t < t_{fault}$: `is_anomaly = 0`, `fault_category = "NOMINAL"`
  - For $t \ge t_{fault}$: `is_anomaly = 1`, `fault_category` mapped to failure mode (`fiml` -> `INTAKE_MANIFOLD_LEAK`, `f_pic` -> `INTERCOOLER_FAULT`, `f_wg` -> `WASTEGATE_FAULT`).

### 3.3. Engine Fault DB (`engine_fault_db`)
- **Raw Label Channel:** `Fault` (Integer 0 to 3)
- **Formulation:**
  - `0`: `is_anomaly = 0`, `fault_category = "NOMINAL"`
  - `1`: `is_anomaly = 1`, `fault_category = "RICH_MIXTURE"`
  - `2`: `is_anomaly = 1`, `fault_category = "LEAN_MIXTURE"`
  - `3`: `is_anomaly = 1`, `fault_category = "LOW_VOLTAGE_IGNITION"`

### 3.4. Marine Engine Fault Data (`marine_engine`)
- **Raw Label Source:** `Anomaly State` column and parent directory classification (`AC_Fouling`, `AF_Clogging`, `Injector_Nozzle`, `Pump_Cavitation`, `Turbine_Degradation`).
- **Formulation:**
  - `Reference_Data.csv`: `is_anomaly = 0`, `fault_category = "NOMINAL"`
  - Scenario files: `is_anomaly = Anomaly State`, `fault_category` reflects subsystem degradation.

### 3.5. NASA C-MAPSS Turbofan Benchmark (`nasa_cmapss`)
- **Prognostics Target:** Piecewise linear Remaining Useful Life (RUL) with max saturation horizon $RUL_{max} = 125.0\,\text{cycles}$:
  $$\text{RUL}(u, t) = \min(125.0, T_{fail}(u) - t)$$
  Where $T_{fail}(u)$ is the total lifetime cycles observed for engine unit $u$.
- **Binary Anomaly Flag:** Configured as an early warning alert when $\text{RUL} < 30.0\,\text{cycles}$ (`CRITICAL_DEGRADATION`).

### 3.6. ALFA Autonomous UAV Flight Dataset (`alfa_uav`)
- **Raw Label Source:** Flight folder name (`_engine_failure` vs `_no_failure`).
- **Formulation:**
  - Sequence contains `engine_failure`: `is_anomaly = 1`, `fault_category = "IN_FLIGHT_ENGINE_FAILURE"`
  - Sequence contains `no_failure` or `no_ground_truth`: `is_anomaly = 0`, `fault_category = "NOMINAL_FLIGHT"`

### 3.7. NGAFID Fleet Telemetry (`ngafid_fleet`)
- **Formulation:** In-flight general aviation operational sorties without catastrophic engine shutoff are established as operational nominal baselines (`is_anomaly = 0`, `fault_category = "NOMINAL_FLIGHT"`).

---

## 4. Preservation of 100% Provenance

In every preprocessed output, the original unmapped raw label is stored in `raw_label`. This ensures zero information loss and allows retrospective re-labeling or alternative taxonomy formulations in subsequent ML phases without reprocessing raw source data.
