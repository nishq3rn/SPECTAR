# PROJECT SPECTAR: DATASET STRATEGY & SENSOR COVERAGE MATRIX

**Document ID:** SPECTAR-DOC-004  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Data Strategy & Forensic Inventory  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Non-Negotiable Data Engineering Principles

To maintain strict scientific and aerospace engineering validity, Project SPECTAR operates under five core data governance rules:
1. **Never Invent Dataset Information:** Sensor columns, sampling frequencies, units, and fault labels must reflect actual inspected files. Imaginary sensor channels shall never be fabricated.
2. **Preserve Dataset Identity:** Never concatenate heterogeneous datasets into an indiscriminate table. Every observation carries its source identifier, original units, engine type, and sampling provenance.
3. **Separate Aviation Evidence from Supporting Evidence:** Real general aviation flight data (NGAFID) represents genuine flight dynamics; automotive and marine test benches represent signal processing and physical fault analogs; synthetic runs represent physics-calibrated simulations.
4. **Physical Justification for Synthetic Data:** Synthetic data generation is permitted *only* after identifying documented empirical data gaps, anchored in traceable thermodynamic equations.
5. **No Fake AI Functionality:** Incomplete models or uncalibrated estimators must be explicitly designated as `UNAVAILABLE` or `EXPERIMENTAL`, never filled with random or hardcoded fake metrics.

---

## 2. Forensic Inventory of Workspace Datasets

An empirical inspection of all datasets existing in the Project SPECTAR environment was completed.

```
+---------------------------------------------------------------------------------------------------------+
|                                    WORKSPACE DATASET REGISTRY                                           |
+--------------------+-----------------------+-----------+------------+-----------------------------------+
| Dataset Identifier | Domain / Source       | Files     | Rows/Recs  | Primary Diagnostic Value          |
+--------------------+-----------------------+-----------+------------+-----------------------------------+
| NGAFID GA Archive  | General Aviation Ops  | 401 Parq  | 28,935 Flt | Real flight CHT/EGT & maint logs  |
| LiU-ICE Benchmark  | IC Engine Test Bench  | 61 CSVs   | ~1.2M rows | Manifold leak & sensor gain faults|
| EngineFaultDB      | Automotive Spark-Ign  | 1 CSV     | 55,999 rows| Lab misfire, AFR, emissions faults|
| Marine Engine Data | Marine Heavy Diesel   | 13 CSVs   | ~500k rows | In-cylinder P, injector coking    |
| ALFA UAV Dataset   | Fixed-Wing UAV Flights| 47 Logs   | ~300k rows | Autonomous flight engine failures |
| 3500-DEFault       | Diesel Vibration/Sound| 4 MATs    | Multichannel| Vibration acoustic SNR features  |
| NASA C-MAPSS       | Turbofan Degradation  | 8 TXT/ZIP | ~150k rows | RUL run-to-failure prognostics    |
| Root Engine Datasets| Pre-computed Residual| 4 CSVs    | 9,060 rows | Multi-scenario 82-feature suite   |
| Scenario Telemetry | 1 Hz Flight Scenarios | 6 CSVs    | 1,510 each | Replay streams (normal, faults)   |
+--------------------+-----------------------+-----------+------------+-----------------------------------+
```

### 2.1 Dataset 1: NGAFID Aviation Maintenance Dataset (`all_flights/`)
- **Origin:** National General Aviation Flight Information Database (NGAFID), FAA/University collaborative research archive.
- **Physical System:** General aviation piston aircraft (Cirrus SR20/SR22, Cessna 172 with Lycoming/Continental 4-to-6 cylinder air-cooled engines).
- **Format:** `flight_header.csv` (28,935 rows) + `one_parq/` (401 individual flight Parquet files).
- **Available Monitored Channels:**
  - Electrical: `volt1`, `volt2`, `amp1`, `amp2`
  - Fuel System: `FQtyL`, `FQtyR`, `FFlow` (Fuel Flow, GPH)
  - Lubrication: `OilT` (°F), `OilP` (PSI)
  - Propulsion Speed: `RPM` (Engine speed)
  - Cylinder Thermal: `CHT1`, `CHT2`, `CHT3`, `CHT4` (°F)
  - Exhaust Thermal: `EGT1`, `EGT2`, `EGT3`, `EGT4` (°F)
  - Flight State: `OAT` (°C), `IAS` (knots), `VSpd` (ft/min), `NormAc` (G-load), `AltMSL` (ft)
  - Indices: `timestep`, `cluster`, `Master Index`
- **Maintenance & Fault Labels:**
  - 10,140 flights labeled with `intake gasket leak/damage`
  - 5,219 flights labeled with `rocker cover leak/loose/damage`
  - 1,294 flights labeled with `baffle crack/damage/loose/miss`
  - 670 flights labeled with `engine run rough`
  - 643 flights labeled with `engine failure/fire/time out`
  - 617 flights labeled with `cylinder compression issue`
  - 153 flights labeled with `cylinder head/exhaust gas temperature issue`
  - 141 flights labeled with `magneto failure`
  - 130 flights labeled with `oil leak/pressure issue`
  - Temporal relative tags: `before_after` (`before`: 12,140, `after`: 10,291, `same`: 6,504) and `date_diff`.
- **Role in SPECTAR:** **Primary Aviation Ground Truth.** Validates multi-cylinder thermal imbalance patterns, oil pressure-temperature dynamics, and real degradation trends prior to logged maintenance actions.

### 2.2 Dataset 2: LiU-ICE Engine Fault Benchmark (`trainingdata/`, `testdata/`)
- **Origin:** Linköping University Department of Electrical Engineering (Vehicular Systems Division).
- **Physical System:** Dynamic engine dynamometer test bench (turbocharged internal combustion engine with wastegate and intercooler).
- **Format:** 44 training CSV files (`trainingdata/`) and 17 test CSV files (`testdata/`) across FTP-75 and WLTP dynamic driving cycles.
- **Available Monitored Channels:**
  - `time` (seconds)
  - `Intercooler_pressure` (Pa)
  - `intercooler_temperature` (K)
  - `intake_manifold_pressure` (Pa)
  - `air_mass_flow` (kg/s)
  - `engine_speed` (rad/s and RPM)
  - `throttle_position` (%)
  - `wastegate_position` (0–1 fraction)
  - `injected_fuel_mass` (kg/cycle)
  - `ambient_pressure` (Pa), `ambient_temperature` (K)
- **Calibrated Fault Injectors:**
  - Sensor Gain Faults: Intercooler pressure sensor scaling (`f_pic_085` to `f_pic_115`), intake manifold pressure sensor scaling (`f_pim_085` to `f_pim_115`).
  - Physical Leakage Faults: Intake manifold air leakage via calibrated apertures (`wltp_f_iml_4mm.csv`).
  - Baseline Healthy: `ftp75city2_NF.csv`, `wltp_NF_2.csv`.
- **Role in SPECTAR:** **Physics Induction & Leak Benchmark.** Provides calibrated ground truth for turbocharger boost control, manifold filling dynamics, and induction air leaks.

### 2.3 Dataset 3: EngineFaultDB (`EngineFaultDB-main/`)
- **Origin:** IEEE Access 2023 Published Research Dataset (Vergara et al.).
- **Physical System:** Automotive C14NE 1.4L 4-cylinder spark ignition engine on an engine test stand.
- **Format:** `EngineFaultDB_Final.csv` (55,999 records, 14 continuous parameters + 1 categorical label).
- **Available Monitored Channels:**
  - `MAP` (Manifold Absolute Pressure, kPa), `TPS` (Throttle Position, %)
  - `Force` (N), `Power` (kW), `RPM` (Speed)
  - `Consumption L/H`, `Consumption L/100KM`, `Speed` (km/h)
  - Exhaust Emissions: `CO` (%), `HC` (ppm), `CO2` (%), `O2` (%), `Lambda` ($\lambda$), `AFR`
- **Fault Classifications:**
  - `Fault 0`: Normal Operation (16,000 samples, 28.57%)
  - `Fault 1`: Ignition Failure / Spark Plug Misfire (10,998 samples, 19.64%)
  - `Fault 2`: Air-Fuel Mixture Imbalance / Vacuum Leak (15,000 samples, 26.79%)
  - `Fault 3`: Sensor Fault / Throttle Position Degradation (14,001 samples, 25.00%)
- **Role in SPECTAR:** **Combustion & Lambda Diagnostic Analog.** Calibrates misfire and rich/lean mixture detection algorithms.

### 2.4 Dataset 4: Marine Engine Fault Dataset (`Marine_Engine_Fault_Data/`)
- **Origin:** Kotka Maritime Research Centre / Aalto University / NMRI Tokyo (BahooToroody et al., Scientific Data).
- **Physical System:** Matsui Iron Works MU323DGSC large 4-stroke marine diesel engine.
- **Format:** 13 CSV files across baseline and 4 discrete fault classes.
- **Available Monitored Channels (70 total):**
  - High-precision in-cylinder pressures: `Max. In-Cylinder Press. No.1..3`, `Min. In-Cylinder Press. No.1..3`
  - Turbocharger & Coolant: `Compressor Filter Loss`, `Charge Air Press.`, `Water Brake Weight`
  - Fuel & Thermal: `Fuel Flow`, `No.1..3 Exh.Gas Temp.`
- **Fault Classes:**
  - Air Cooler Fouling (`AC_Fouling/` at 40%, 60%, 75%, 85% load)
  - Air Filter Clogging (`AF_Clogging/` at 40%, 60%, 75%, 85% load)
  - Clogged Injector Nozzles (`Injector_Nozzle/`)
  - Cooling Water Pump Cavitation (`Pump_Cavitation/`)
- **Role in SPECTAR:** **Heavy-Fuel Aero-Diesel Analog.** Austro Engine E4P is a compression-ignition common-rail diesel; marine diesel data provides the physical relationships for injector coking and heat exchanger fouling.

### 2.5 Dataset 5: ALFA Autonomous UAV Failure Dataset (`ALFA dataset/`)
- **Origin:** Carnegie Mellon University AIR Lab (Keipour et al.).
- **Physical System:** CarbonZ autonomous fixed-wing UAV executing autonomous search patterns.
- **Format:** 47 flight logs in processed CSV and raw Dataflash format.
- **Available Monitored Channels:** Full IMU (accelerations, angular rates), GPS trajectories, airspeed, throttle commands, and emergency trajectories.
- **Fault Scenarios:** In-flight complete engine failure, control surface failure, and autonomous emergency glide trajectories.
- **Role in SPECTAR:** **Aircraft Flight Dynamics & RTB Glider Validation.** Validates the flight dynamics model during engine failure and emergency glide reachability calculations.

### 2.6 Dataset 6: 3500-DEFault Diesel Fault Dataset (`Diesel Engine Faults Features Dataset/`)
- **Origin:** University research benchmark on internal combustion acoustic and vibration diagnostics.
- **Physical System:** Multicylinder diesel engine operated at 2,500 RPM.
- **Format:** 4 MATLAB `.mat` files across 0 dB, 15 dB, 30 dB, and 60 dB Signal-to-Noise Ratio (SNR).
- **Role in SPECTAR:** **Acoustic & Vibration Noise Robustness.** Tests spectral feature extraction under extreme airborne acoustic noise.

### 2.7 Dataset 7: NASA C-MAPSS Turbofan Run-to-Failure (`C-MAPSS-main/`)
- **Origin:** NASA Prognostics Center of Excellence.
- **Format:** Text files (FD001 to FD004) recording multi-sensor trajectories from nominal health to catastrophic failure.
- **Role in SPECTAR:** **Prognostic Architecture Validation.** Benchmarks remaining useful life (RUL) curve-fitting and degradation prediction algorithms.

### 2.8 Workspace Root Datasets (`engine_dataset.csv`, `engine_health_results.csv`, `telemetry_*.csv`)
- **Content:**
  - `engine_dataset.csv`: 9,060 rows, 17 channels, covering 8 flight phases and 5 fault scenarios (normal, misfire, high vibration, low oil pressure, overheating).
  - `engine_residual_features.csv`: 82 engineered residual features (differentials, z-scores, rolling means, variance ratios, persistence counters).
  - `engine_health_results.csv`: 112 columns including machine learning anomaly predictions, health index, status levels, persistence, and feature attributions.
  - 6 Individual Scenario Files: 1,510 seconds each at 1 Hz resolution for deterministic playback.

---

## 3. Preliminary Sensor Coverage Matrix

The table below maps the physical channels across all investigated datasets:

| Monitored Parameter | Target Aero-Diesel | NGAFID (GA) | LiU-ICE (Bench) | EngineFaultDB | Marine Diesel | ALFA (UAV) | Root CSVs |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Engine Speed (RPM)** | [X] | [X] (`RPM`) | [X] (`engine_speed`) | [X] (`RPM`) | [X] (`Engine Speed`) | [X] | [X] (`rpm`) |
| **Throttle Demand (%)** | [X] | [P] (Derived) | [X] (`throttle_position`) | [X] (`TPS`) | [P] (`Load Program`) | [X] | [X] (`throttle_percent`) |
| **Manifold Pressure (MAP)** | [X] | [P] (Lycoming) | [X] (`intake_manifold_p`) | [X] (`MAP`) | [X] (`Charge Air Press`) | [-] | [X] (Simulated) |
| **Cylinder Head Temp (CHT)** | [X] (1-4) | [X] (`CHT1..4`) | [-] | [-] | [-] | [-] | [X] (`cht_c`) |
| **Exhaust Gas Temp (EGT)** | [X] (1-4) | [X] (`EGT1..4`) | [-] | [-] | [X] (`No.1..3 Exh.Gas`) | [-] | [X] (`egt_c`) |
| **Oil Temperature** | [X] | [X] (`OilT`) | [-] | [-] | [P] (`Cooling`) | [-] | [X] (`oil_temperature_c`) |
| **Oil Pressure** | [X] | [X] (`OilP`) | [-] | [-] | [P] (`Lubrication`) | [-] | [X] (`oil_pressure_bar`) |
| **Fuel Flow Rate** | [X] | [X] (`FFlow`) | [X] (`injected_fuel`) | [X] (`Consumption L/H`) | [X] (`Fuel Flow`) | [-] | [X] (`fuel_flow_l_h`) |
| **Fuel Pressure** | [X] | [-] | [-] | [-] | [P] (`Fuel System`) | [-] | [X] (`fuel_pressure_bar`) |
| **Vibration (g RMS)** | [X] | [P] (`NormAc`) | [-] | [-] | [-] | [X] (IMU) | [X] (`vibration_g`) |
| **Airspeed (IAS)** | [X] | [X] (`IAS`) | [-] | [X] (`Speed`) | [-] | [X] (`Airspeed`) | [P] (Flight Phase) |
| **Pressure Altitude** | [X] | [X] (`AltMSL`) | [-] | [-] | [-] | [X] (`Altitude`) | [P] (Atmospheric) |
| **Ambient Temp (OAT)** | [X] | [X] (`OAT`) | [X] (`ambient_temp`) | [-] | [X] (`Ambient`) | [-] | [X] (`ambient_temp_c`) |
| **In-Cylinder Pressure** | [X] (Internal) | [-] | [-] | [-] | [X] (`Cyl Press 1..3`) | [-] | [-] |
| **Exhaust Lambda ($\lambda$)** | [X] | [-] | [-] | [X] (`Lambda`, `AFR`) | [-] | [-] | [-] |

*Legend: `[X]` Directly Measured; `[P]` Proxy / Derived Channel; `[-]` Absent.*

---

## 4. Domain Separation & Transferability Taxonomy

To prevent methodological cross-contamination, Project SPECTAR categorizes data sources into three explicit evidentiary tiers:

```mermaid
graph TD
    subgraph Tier 1: Real Flight Evidence
        NGAFID["NGAFID Aviation Flights<br>(Aero-piston flight profiles, real maintenance labels)"]
        ALFA["ALFA Autonomous UAV Flights<br>(Real aircraft dynamics, engine failure trajectories)"]
    end

    subgraph Tier 2: Ground Test Bench Evidence
        LIU["LiU-ICE Engine Bench<br>(Calibrated manifold leaks, turbo boost, sensor gain)"]
        EFDB["EngineFaultDB Automotive Bench<br>(Misfire, AFR, lambda emissions)"]
        MAR["Marine Diesel Engine<br>(In-cylinder pressure, injector coking, pump cavitation)"]
    end

    subgraph Tier 3: Physics-Calibrated Synthetic Evidence
        SYNTH["SPECTAR Synthetic Aero-Diesel Simulator<br>(Austro E4P AE330 high-altitude envelope, 0-30k ft)"]
    end

    Tier 1 -->|Validation of Aviation Envelope| SPECTAR_TWIN[SPECTAR Digital Twin Engine]
    Tier 2 -->|Calibration of Component Fault Physics| SPECTAR_TWIN
    Tier 3 -->|Extension to Unseen High-Altitude Degradation| SPECTAR_TWIN
```

### 4.1 Evidentiary Boundaries
- **Aviation Authenticity:** Real flight operational variability (atmospheric turbulence, pilot throttle adjustments, flight levels) is derived strictly from Tier 1.
- **Physical Fault Mechanics:** Specific failure modes absent from general aviation logs (e.g., discrete 4mm manifold puncture, injector nozzle orifice fouling) are calibrated using Tier 2 test benches.
- **High-Altitude UAV Envelope:** Neither NGAFID (predominantly unpressurized GA below 12,000 ft) nor automotive benches reach 25,000 ft MALE cruise. Tier 3 fills this gap using the certified thermodynamic model of the Austro Engine E4P.

---

## 5. Physical Justification & Governance for Synthetic Data

### 5.1 Justification of Need
Synthetic data is required in Project SPECTAR for three precise reasons:
1. **Altitude Envelope Extension:** No open-access flight recorder dataset exists for a MALE UAV aero-diesel cruising at 25,000 ft for 24 continuous hours.
2. **Controlled Degradation Trajectories:** Aviation maintenance logs record failures *after* they occur, rarely providing continuous 100-hour run-to-failure telemetry leading up to bearing seizure or valve burn.
3. **Sensor-to-Residual Calibration:** Training residual-based anomaly detectors requires ground-truth zero-residual baselines across all combinations of RPM, altitude, and OAT.

### 5.2 Synthetic Data Generation Protocol
- Every synthetic record generated in Phase 4 must:
  1. Be generated from the validated thermodynamic equations of Document `TARGET_ENGINE_SELECTION.md`.
  2. Embed the immutable metadata attribute: `"provenance": "SYNTHETIC_AERO_DIESEL_V1"`.
  3. Include stochastic sensor noise ($\mathcal{N}(0, \sigma_{\text{sensor}}^2)$) and environmental turbulence based on real NGAFID noise profiles.
  4. Undergo statistical distribution validation (Kolmogorov-Smirnov test against real flight telemetry) before inclusion in training sets.
