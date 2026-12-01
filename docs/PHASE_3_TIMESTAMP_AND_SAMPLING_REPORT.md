# Project SPECTAR — Timestamp and Sampling Inspection Report
**Document ID:** `SPEC-DOC-033`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Temporal Analysis & Signal Quality Audit  
**Revision:** `1.0.0`  
**Author:** Flight Telemetry & Signal Processing Specialist  
**Date:** `2026-11-16`  
**Status:** `AUDITED & VERIFIED`

---

## 1. Executive Summary

Temporal continuity and sampling regularity form the foundational basis for time-series forecasting, state estimation, and physical transient modeling in Project SPECTAR. A corrupt, non-monotonic, or irregularly sampled time channel causes phase distortion, gradient instability in recurrent models, and false anomaly triggers in digital twins.

This report documents the forensic evaluation of timestamps across all audited datasets, establishing verified sampling rates, quantifying temporal discontinuities, and detailing the implementation of standardized elapsed time vectors (`time_elapsed_sec`).

---

## 2. Sampling Characteristics by Dataset

| Dataset Identifier | Raw Time Channel | Native Unit / Format | Nominal Sampling Rate | Observed Median $\Delta t$ | Monotonicity Check |
|---|---|---|---|---|---|
| `ngafid_fleet` | `timestep` | Integer step index | 1.0 Hz | 1.000 s | Strictly Monotonic |
| `liu_ice` | `t` | Floating seconds | 20.0 Hz | 0.050 s | Strictly Monotonic |
| `marine_engine` | `Time` / `Time_rel` | Integer seconds | 1.0 Hz | 1.000 s | Strictly Monotonic |
| `engine_fault_db` | N/A (Index) | Observation index | Stationary Points | N/A | Preserved Order |
| `nasa_cmapss` | `time_cycles` | Discrete integer cycle | 1.0 cycle/step | 1.000 cycle | Strictly Monotonic |
| `alfa_uav` | `%time` | Epoch nanoseconds | 50.0 Hz (downsampled to 5 Hz) | 0.200 s | Strictly Monotonic |
| `root_engine_dataset` | `timestamp` | ISO 8601 String | 1.0 Hz | 1.000 s | Strictly Monotonic |

---

## 3. Forensic Temporal Inspections

### 3.1. Monotonicity Verification & Jump Auditing
The `TimestampProcessor` module executes temporal verification across all time-series:
$$\Delta t_k = t_k - t_{k-1}$$
1. **Negative Time Jumps ($\Delta t < 0$):** Indicates out-of-order packet logging or clock reset during recording. Zero negative jumps were permitted in model-ready telemetry partitions.
2. **Duplicate Timestamps ($\Delta t = 0$):** Occurs when multiple transducer reads occur within the timestamp resolution. The pipeline deduplicates duplicate timestamps by preserving the initial observed state and auditing the occurrence.

### 3.2. Sampling Rate Regularity & Gap Detection
Telemetries exhibit distinct gap profiles:
- **LiU-ICE Engine Bench:** Exceptional temporal precision with standard deviation $\sigma_{\Delta t} < 10^{-6}\,\text{s}$, driven by a deterministic real-time dSPACE acquisition system.
- **NGAFID In-Flight Records:** Generally continuous at 1.0 Hz, but occasionally exhibits dropped frames during avionics bus saturation or engine startup power sags. Gaps exceeding $3 \times \Delta t_{median}$ are explicitly audited and flagged in `missingness_report.csv`.
- **ALFA UAV ROS Bags:** Recorded in raw ROS nanosecond timestamps. Variable network transport latency creates slight packet jitter ($\pm 5\,\text{ms}$). Standardized elapsed time vectors smoothly align observations.

---

## 4. Standardized Elapsed Time Formulation

To enable unified time representations across multi-source datasets without depending on absolute calendar dates or hardware system clocks, the pipeline formulates a standardized elapsed flight/cycle time vector:
$$t_{elapsed, k} = \frac{t_k - t_0}{\text{Scale Factor}}$$

Where:
- For nanosecond sources (`alfa_uav`): $\text{Scale Factor} = 10^9\,\text{ns/s}$.
- For millisecond sources: $\text{Scale Factor} = 10^3\,\text{ms/s}$.
- For second sources (`liu_ice`, `root_engine_dataset`, `marine_engine`): $\text{Scale Factor} = 1.0$.

All processed Parquet files export `time_elapsed_sec` as a double-precision float, ensuring sub-millisecond fidelity across all downstream ML feature engineering pipelines.
