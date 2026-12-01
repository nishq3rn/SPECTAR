# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Degradation Modeling & Remaining Useful Life (RUL) Feasibility Analysis
**Document ID:** `SPEC-DOC-073`  
**Classification:** Prognostics Engineering & Scientific Feasibility Report  
**Subsystem:** Machine Learning / Degradation Modeling (`ml/degradation/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary: The Aviation Prognostics Reality

A common failure in academic predictive maintenance projects is claiming that an algorithm has "predicted the Remaining Useful Life of an aircraft engine" when the underlying dataset either lacks run-to-failure evidence or originates from a completely different physical machine (e.g., testing on turbofan gas turbines and claiming aero-diesel results).

In certified aviation:
1. **Mandatory Time-Between-Overhaul (TBO):** Aero-piston aircraft engines are subject to strict regulatory time limits (e.g., Austro AE330 TBO is 1,800 flight hours). Operators perform preventative overhauls long before mechanical parts suffer structural failure. Consequently, **real-world run-to-failure telemetry datasets for aero-piston engines do not exist in the public domain**.
2. **Degradation Physics Differences:**
   - Turbofan engines (NASA C-MAPSS) degrade primarily via high-pressure turbine blade creep, stator erosion, and compressor fouling across hundreds of discrete flight cycles.
   - Aero-piston diesel engines (AE330) degrade via piston ring blow-by, cylinder liner scuffing, common-rail injector nozzle cavitation, and lubrication oil oxidation.

Project SPECTAR refuses to fabricate synthetic RUL claims. This document establishes the **Prognostics Feasibility Analysis**, documents data gaps, and defines the role of exploratory proxy modeling.

---

### 2. Task E Feasibility Assessment Matrix

| Engine Dataset | Degradation Evidence Available? | Independent Engine Count | Failure Endpoint Defined? | Feasibility Classification |
| :--- | :---: | :---: | :---: | :--- |
| **synthetic_ae330** | Progressive fault injection over minutes/hours | 9 curated simulation runs | Operational parameter limit exceedance | **CONDITIONALLY SUPPORTED** (Synthetic verification only; lacks real endurance fatigue) |
| **ngafid_fleet** | Routine operational flights | 16 flights (different airframes) | **NO** (All flights landed safely) | **UNSUPPORTED** (No degradation progression) |
| **root_engine_dataset** | Short testbed runs | Single testbed | **NO** (Fault injections only) | **UNSUPPORTED** (No lifetime progression) |
| **liu_ice** | Steady-state mapping | 3 test runs | **NO** | **UNSUPPORTED** |
| **nasa_cmapss** | Complete run-to-failure cycle trajectories | 100 independent engines | **YES** (Functional stall threshold) | **EXPLORATORY PROXY METHODOLOGY ONLY** (Turbofan domain; non-piston) |

---

### 3. Exploratory Proxy Methodology Study (NASA C-MAPSS)

To verify that SPECTAR's prognostics architecture, feature trend extractors, group-by-engine cross-validation, and lifetime error metrics function correctly, an exploratory study was executed on the gold-standard NASA C-MAPSS run-to-failure benchmark (`FD001` subset compiled in `data/model_ready/rul_prognostics/`):
- **Samples:** 20,631 cycles across 100 engines.
- **Target:** Piecewise linear Remaining Useful Life:
  $$\text{RUL}_{\text{piecewise}}[k] = \min(\text{RUL}_{\text{true}}[k], \text{RUL}_{\text{cap}}), \quad \text{RUL}_{\text{cap}} = 125.0\,\text{cycles}$$
- **Evaluator:** Root Mean Squared Error (RMSE) and Mean Absolute Error (MAE) evaluated on independent holdout engine units.

---

### 4. Roadmap to Full Aero-Piston RUL Support

To transition SPECTAR's RUL module from an exploratory prototype to a certified aero-piston capability, the following empirical evidence must be collected:
1. **Accelerated Dyno Endurance Runs:** Multi-hundred-hour dynamometer endurance testing of Austro AE330 engines with controlled lube contamination or high-cycle thermal fatigue.
2. **Oil Analysis Correlation:** Periodic spectrometry oil samples ($Fe, Al, Cu, Cr$ wear metals in ppm) correlated with real-time oil pressure and temperature trends.
3. **Fleet Component Teardowns:** Borescope inspection measurements of cylinder wall honing cross-hatch depth recorded alongside flight history.
