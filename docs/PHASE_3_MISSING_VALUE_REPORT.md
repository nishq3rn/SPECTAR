# Project SPECTAR — Missing Value Analysis and Imputation Report
**Document ID:** `SPEC-DOC-035`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Data Quality & Imputation Policy  
**Revision:** `1.0.0`  
**Author:** Flight Data Quality & Machine Learning Scientist  
**Date:** `2026-11-16`  
**Status:** `AUDITED & VERIFIED`

---

## 1. Executive Summary

Missing observations in flight telemetry systems are physical realities resulting from digital bus transmission losses, electromagnetic interference (EMI), sensor initialization latencies, or catastrophic transducer wire breaks. In predictive maintenance of aero-piston engines, **the pattern of missingness itself frequently contains diagnostic signal**. A sensor that intermittently drops out may indicate connector fretting, harness degradation, or severe engine vibration.

Traditional data-science techniques—such as dropping incomplete rows, mean imputation, spline interpolation, or bidirectional KNN—are strictly forbidden in Project SPECTAR because:
1. **Row Deletion Destroys Temporal Sequences:** Dropping time steps alters differential terms ($\frac{dx}{dt}$), invalidates Kalman filters, and breaks recurrent time horizons.
2. **Global Imputation Destroys Thermodynamics:** Replacing missing cylinder head temperature with a global mean ($160\,^\circ\text{C}$) during idle or climb states violates the first law of thermodynamics.
3. **Bidirectional Imputation Introduces Lookahead Leakage:** Using future values ($t > t_{now}$) to fill current missing values creates artificial predictive performance that collapses during online deployment.

---

## 2. Causal Imputation Policy & Missingness Indicators

Project SPECTAR implements a **causal, bounded-gap forward-fill policy** coupled with **explicit missingness indicators**:

### 2.1. Bounded Causal Forward-Fill
For transient telemetry dropouts of duration $\tau \le \tau_{max}$ (where $\tau_{max} = 5.0\,\text{s}$ or 5 samples at 1.0 Hz):
$$\hat{x}(t) = x(t - \Delta t)$$
The sensor's last physically observed state is held constant until reconnection. If $\tau > \tau_{max}$, imputation ceases, preventing unphysical steady-state hallucinations across prolonged outages.

### 2.2. Explicit Binary Missingness Indicators (`_isna`)
Whenever a monitored sensor channel contains missing values, the pipeline generates an associated binary column:
$$m_i(t) = \begin{cases} 1 & \text{if } x_i(t) \text{ was originally missing} \\ 0 & \text{if } x_i(t) \text{ was physically observed} \end{cases}$$
This provides the downstream neural network and digital twin with explicit, simultaneous knowledge of both the held state and the transducer observability status.

---

## 3. Dataset Missingness Audit Results

The table below summarizes missingness before and after preprocessing across the audited datasets:

| Dataset Identifier | Monitored Channels Evaluated | Raw Null Percentage | Imputed Sample Count | Processed Null Percentage | Generated Indicator Columns | Imputation Method |
|---|---|---|---|---|---|---|
| `root_engine_dataset` | `engine_rpm`, `cht_c`, `egt_c`, `oil_pressure_bar`, `oil_temperature_c` | 0.00% | 0 | 0.00% | None needed | None |
| `liu_ice` | `engine_rpm`, `manifold_pressure_bar` | 0.00% | 0 | 0.00% | None needed | Causal FFill (limit=5) |
| `engine_fault_db` | `engine_rpm`, `manifold_pressure_bar` | 0.00% | 0 | 0.00% | None needed | None |
| `marine_engine` | `cyl_1_pmax_bar`, `engine_rpm` | 0.00% | 0 | 0.00% | None needed | Causal FFill (limit=5) |
| `nasa_cmapss` | `t24_c`, `t30_c`, `p30_bar` | 0.00% | 0 | 0.00% | None needed | None |
| `alfa_uav` | `imu_accel_norm_g` | 0.00% | 0 | 0.00% | None needed | Causal FFill (limit=5) |
| `ngafid_fleet` | `engine_rpm`, `cht_1_c`, `oil_pressure_bar`, `oil_temperature_c` | 0.22% | 728 | 0.00% | `cht_1_c_isna`, `oil_pressure_bar_isna` | Causal FFill (limit=5) + Indicator |

---

## 4. Manifest Record

All missingness statistics, imputed counts, and remaining null rates are exported to `data/manifests/missingness_report.csv` for independent compliance verification.
