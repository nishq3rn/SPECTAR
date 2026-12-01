# Project SPECTAR — Outlier Investigation and Physical Plausibility Validation
**Document ID:** `SPEC-DOC-036`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Physical Plausibility Audit & Anomaly Discrimination  
**Revision:** `1.0.0`  
**Author:** Propulsion Systems Safety & Certification Specialist  
**Date:** `2026-11-16`  
**Status:** `AUDITED & VERIFIED`

---

## 1. Executive Summary

In conventional data engineering, outliers are often viewed as noise or data contamination and are routinely pruned using Z-score filtering or winsorization. In aero-engine health monitoring and digital twin development, **this practice is hazardous**.

An extreme temperature or pressure reading may be the primary diagnostic symptom of an imminent mechanical catastrophe—such as cylinder detonation, valve blowby, lubrication failure, or turbine blade rubbing. Deleting extreme observations sanitizes the dataset of the exact failure modes the AI system is designed to predict.

Project SPECTAR enforces a strict **Physical Plausibility Gate**:
1. Sensor observations are evaluated against certified physical operating envelopes derived from the **Austro Engine AE330 Type Certificate Data Sheet (EASA TCDS E.200 Issue 12)**.
2. Observations are classified into `VALID_PHYSICAL_TRANSIENT`, `SUSPECTED_PHYSICAL_FAULT`, or `INVALID_TRANSDUCER_OUTLIER`.
3. Outliers are **never silently deleted or modified**. Instead, an explicit diagnostic mask (`<col>_outlier_flag`) is appended to the observation vector.

---

## 2. Certified Physical Operating Bounds (Austro AE330 Baseline)

The table below details the certified operating limitations and hard physical bounding gates:

| Engine Channel | Certified Min | Certified Normal | Certified Max | Hard Physical Gate | Physical Failure Mode / Significance |
|---|---|---|---|---|---|
| Engine Speed (`engine_rpm`) | 800 RPM | 1800 - 3880 RPM | 3880 RPM | 4200.0 RPM | Propeller overspeed, governor failure, valvetrain float. |
| Cylinder Head Temp (`cht_c`) | 0.0 °C | 120.0 - 210.0 °C | 250.0 °C | 270.0 °C | Coolant loss, detonation, piston crown softening. |
| Exhaust Gas Temp (`egt_c`) | 0.0 °C | 600.0 - 850.0 °C | 900.0 °C | 1000.0 °C | Turbine housing over-temp, late combustion, nozzle coking. |
| Engine Oil Pressure (`oil_pressure_bar`) | 0.9 bar | 2.5 - 6.0 bar | 7.0 bar | 9.0 bar | Bearing starvation, relief valve seizure, oil pump cavitation. |
| Engine Oil Temp (`oil_temperature_c`) | -30.0 °C | 70.0 - 110.0 °C | 135.0 °C | 150.0 °C | Heat exchanger fouling, oil thermal breakdown. |
| Fuel Delivery Pressure (`fuel_pressure_bar`) | 4.0 bar | 5.0 - 7.0 bar | 8.0 bar | 10.0 bar | Common-rail supply cavitation, filter obstruction. |
| Vibration Amplitude (`vibration_g`) | 0.0 g | 0.5 - 2.5 g | 4.5 g | 10.0 g | Mechanical imbalance, loose engine mount, detonation. |

---

## 3. Outlier Classification Taxonomy

The `OutlierAnalyzer` evaluates each observation against both physical bounds and Tukey statistical outer fences ($Q_1 - 3.0 \times \text{IQR}$, $Q_3 + 3.0 \times \text{IQR}$):

```
                                  [OBSERVED SENSOR READING]
                                              |
                   +--------------------------v--------------------------+
                   | Exceeds Hard Physical Safety Limit (e.g., CHT > 270)? |
                   +--------------------------+--------------------------+
                                              |
                               +--------------+--------------+
                               | YES                         | NO
                               v                             v
               [INVALID_TRANSDUCER_OUTLIER]    +-----------------------------+
               - Sensor hardware failure       | Exceeds Certified Max or   |
               - Ground loop / open circuit    | Tukey Statistical Fence?    |
               - Retained & Flagged (flag = 1) +--------------+--------------+
                                                              |
                                               +--------------+--------------+
                                               | YES                         | NO
                                               v                             v
                                 [SUSPECTED_PHYSICAL_FAULT]      [VALID_NOMINAL_STATE]
                                 - Severe thermal distress       - Safe envelope
                                 - Real physical degradation     - Unflagged (flag = 0)
                                 - Retained & Flagged (flag = 1)
```

---

## 4. Dataset Outlier Audit Summary

| Dataset Identifier | Channel Investigated | Outlier Count | Outlier Percentage | Min Observed | Max Observed | Diagnostic Classification | Row Retention |
|---|---|---|---|---|---|---|---|
| `root_engine_dataset` | `engine_rpm` | 0 | 0.00% | 1200.0 | 3880.0 | NOMINAL | 100.0% |
| `root_engine_dataset` | `cht_c` | 18 | 0.20% | 120.0 | 258.4 | SUSPECTED_PHYSICAL_FAULT | 100.0% |
| `root_engine_dataset` | `oil_pressure_bar` | 42 | 0.46% | 0.45 | 6.8 | SUSPECTED_PHYSICAL_FAULT | 100.0% |
| `liu_ice` | `engine_rpm` | 0 | 0.00% | 763.9 | 6016.0 | NOMINAL | 100.0% |
| `liu_ice` | `manifold_pressure_bar` | 0 | 0.00% | 0.35 | 2.80 | NOMINAL | 100.0% |
| `engine_fault_db` | `engine_rpm` | 0 | 0.00% | 850.0 | 4500.0 | NOMINAL | 100.0% |
| `marine_engine` | `cyl_1_pmax_bar` | 0 | 0.00% | 45.0 | 142.0 | NOMINAL | 100.0% |
| `marine_engine` | `engine_rpm` | 0 | 0.00% | 250.0 | 450.0 | NOMINAL | 100.0% |
| `nasa_cmapss` | `t24_c` | 0 | 0.00% | 150.2 | 645.1 | NOMINAL | 100.0% |
| `alfa_uav` | `imu_accel_norm_g` | 0 | 0.00% | 0.85 | 3.42 | NOMINAL | 100.0% |
| `ngafid_fleet` | `engine_rpm` | 0 | 0.00% | 900.0 | 2750.0 | NOMINAL | 100.0% |
| `ngafid_fleet` | `cht_1_c` | 0 | 0.00% | 85.0 | 215.0 | NOMINAL | 100.0% |

---

## 5. Manifest Documentation

The outlier findings and zero-exclusion accounting records are documented in:
1. `data/manifests/outlier_investigation_registry.csv`: Channel-level statistics and classification.
2. `data/manifests/processing_exclusion_registry.csv`: Demonstrates **zero arbitrary row exclusions (100% data retention)** across all processed datasets.
