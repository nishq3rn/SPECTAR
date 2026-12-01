# Project SPECTAR — Dataset Source Register & Provenance Record
**Document ID:** `SPEC-DOC-020`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Scientific Data Governance & Traceability Record  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Governance Principles & Register Purpose

The **Dataset Source Register** establishes absolute provenance, licensing compliance, and traceability for all real-world and experimental datasets investigated for Project **SPECTAR** (*AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero-Piston Engines used in MALE UAVs*).

Every dataset is assigned an immutable internal identifier. No source information is assumed; all entries are cross-referenced against actual files in the workspace and published scientific literature.

---

## 2. Master Dataset Source Inventory

```
+----------------------------------------------------------------------------------------------------------------------+
|                                            MASTER DATASET SOURCE REGISTER                                            |
+----+--------------------+-----------------------+-----------------------------+-----------------+--------------------+
| ID | Dataset Identifier | Domain / Source       | Physical System             | Format          | Local Status       |
+----+--------------------+-----------------------+-----------------------------+-----------------+--------------------+
| 01 | ngafid_fleet       | General Aviation Ops  | Lycoming/Continental Piston | Parquet + CSV   | VERIFIED_PRESENT   |
| 02 | liu_ice            | IC Engine Test Bench  | 4-Cyl Turbocharged SI Bench | CSV             | VERIFIED_PRESENT   |
| 03 | engine_fault_db    | Automotive Test Stand | C14NE 1.4L 4-Cyl SI Stand   | CSV             | VERIFIED_PRESENT   |
| 04 | marine_engine      | Marine Heavy Diesel   | Matsui MU323DGSC Diesel     | CSV             | VERIFIED_PRESENT   |
| 05 | alfa_uav           | Autonomous UAV Flight | CarbonZ Fixed-Wing (Elec)   | CSV+Bag+Flash   | VERIFIED_PRESENT   |
| 06 | 3500_default       | Diesel Acoustic Bench | Multicylinder Diesel Bench  | MATLAB (.mat)   | VERIFIED_PRESENT   |
| 07 | nasa_cmapss        | Turbofan Degradation  | Commercial Turbofan Sim     | Delimited Text  | VERIFIED_PRESENT   |
| 08 | root_engine_dataset| Calibrated Flight Sim | Austro Engine AE330 Diesel  | CSV             | VERIFIED_PRESENT   |
| 09 | open_engine_data   | GA Flight Portal      | General Aviation Piston     | JPI Log Portal  | UNAVAILABLE_BULK   |
+----+--------------------+-----------------------+-----------------------------+-----------------+--------------------+
```

---

## 3. Comprehensive Dataset Profiles & Provenance

### 3.1 `ngafid_fleet`: NGAFID Aviation Maintenance Dataset
- **Internal ID:** `ngafid_fleet`
- **Formal Title:** National General Aviation Flight Information Database — Aviation Maintenance Dataset
- **Publisher / Research Team:** University of North Dakota (UND) / Federal Aviation Administration (FAA) (H. Yang, H. Zhang, et al.)
- **Persistent DOI:** [10.5281/zenodo.6624956](https://doi.org/10.5281/zenodo.6624956)
- **Official Repository:** Zenodo & GitHub (`hyang0129/NGAFIDDATASET`)
- **License / Terms:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Physical Propulsion Architecture:** General aviation air-cooled horizontally opposed 4- and 6-cylinder piston engines (Lycoming O-360 / IO-360, Continental IO-550 installed on Cirrus SR20/SR22 and Cessna 172 fleet).
- **Local Storage Path:** `./all_flights/`
- **File Structure:**
  - `flight_header.csv` (28,935 rows, 7 columns) containing logbook maintenance event tags, `before_after` indicators, and `date_diff` intervals.
  - `one_parq/` containing 401 individual flight recordings in Apache Parquet format.
- **Sampling Frequency:** Nominal 1.0 Hz time-series recording.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.2 `liu_ice`: Linköping University IC Engine Fault Benchmark
- **Internal ID:** `liu_ice`
- **Formal Title:** Benchmark Problem for Fault Diagnoses of an Internal Combustion Engine
- **Publisher / Research Team:** Department of Electrical Engineering, Linköping University, Sweden (L. Eriksson, E. Frisk, et al.)
- **License / Terms:** Academic / Open Research Benchmark
- **Physical Propulsion Architecture:** 4-cylinder spark-ignition engine coupled to a dynamic dynamometer test bench equipped with turbocharger, intercooler, and electronic wastegate.
- **Local Storage Path:** `./trainingdata/` and `./testdata/`
- **File Structure:**
  - 41 training CSV files (`trainingdata/`) across FTP-75 and WLTP dynamic drive cycles.
  - 17 test CSV files (`testdata/`) across WLTP drive cycles.
  - `wltp_fault_time.txt` documenting microsecond fault injection onset timestamps.
- **Sampling Frequency:** Exact 20.0 Hz ($\Delta t = 0.05$ seconds).
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.3 `engine_fault_db`: Laboratory Spark-Ignition Engine Benchmark
- **Internal ID:** `engine_fault_db`
- **Formal Title:** EngineFaultDB: A Multi-Fault Internal Combustion Engine Dataset
- **Publisher / Research Team:** IEEE Access 2023 (P. Vergara, R. Paredes, et al.)
- **License / Terms:** Open Access Academic Benchmark (IEEE)
- **Physical Propulsion Architecture:** Chevrolet C14NE 1.4L 4-cylinder naturally aspirated spark-ignition engine on a stationary dynamometer test stand.
- **Local Storage Path:** `./EngineFaultDB-main/`
- **File Structure:**
  - `EngineFaultDB_Final.csv` (55,999 records, 15 columns).
  - `README.md`, `LICENSE`.
- **Sampling Frequency:** Steady-state / discrete operational samples (non-temporal sequence).
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.4 `marine_engine`: Marine Diesel Engine Fault Dataset
- **Internal ID:** `marine_engine`
- **Formal Title:** Experimental Dataset for Condition Monitoring and Fault Diagnosis of a Marine Diesel Engine
- **Publisher / Research Team:** Kotka Maritime Research Centre / Aalto University / National Maritime Research Institute (NMRI), Tokyo (A. BahooToroody et al., Scientific Data, Nature Springer)
- **License / Terms:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Physical Propulsion Architecture:** Matsui Iron Works MU323DGSC 4-stroke marine diesel engine (compression-ignition, turbocharged, heavy fuel).
- **Local Storage Path:** `./Marine_Engine_Fault_Data/`
- **File Structure:**
  - `Reference_Data.csv` (25,304 rows, 70 columns) recording clean baseline reference performance.
  - 16 scenario CSV files across 4 fault classes (`AC_Fouling/`, `AF_Clogging/`, `Injector_Nozzle/`, `Pump_Cavitation/`, `Turbine_Degradation/`).
  - `dataset_index.csv` (16 entries) and `variable_dictionary.csv` (74 documented variables).
- **Sampling Frequency:** 1.0 Hz nominal.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.5 `alfa_uav`: ALFA Autonomous UAV Failure Dataset
- **Internal ID:** `alfa_uav`
- **Formal Title:** AIR Lab Failure and Anomaly (ALFA) Dataset for Fixed-Wing Autonomous UAVs
- **Publisher / Research Team:** Carnegie Mellon University (CMU) Robotics Institute AIR Lab (A. Keipour, M. Mousaei, S. Scherer). Supported by NASA grant `NNX17CL06C`.
- **Persistent Identifier:** [theairlab.org/alfa-dataset](http://theairlab.org/alfa-dataset)
- **License / Terms:** Creative Commons Zero v1.0 Universal (CC0 1.0 Public Domain)
- **Physical Propulsion Architecture:** Carbon-Z fixed-wing autonomous UAV driven by an electric brushless DC motor and electronic speed controller (Pixhawk autopilot).
- **Local Storage Path:** `./ALFA dataset/`
- **File Structure:**
  - `processed/` containing 47 autonomous flight sequence folders with 34-37 ROS topic CSVs per flight.
  - `dataflash/` flight controller logs.
  - `telemetry 2/` ground station recordings.
- **Sampling Frequency:** 50.0 Hz nominal for IMU / angular velocities; 10.0 Hz for GPS and flight controls.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.6 `3500_default`: 3500-DEFault Diesel Vibration & Acoustic Dataset
- **Internal ID:** `3500_default`
- **Formal Title:** 3500-DEFault Diesel Engine Faults Features Dataset under Acoustic Noise
- **Publisher / Research Team:** University Research Benchmark on Diesel Acoustic Condition Monitoring
- **License / Terms:** Open Academic Research Use
- **Physical Propulsion Architecture:** Multicylinder diesel engine operated under steady-state test stand load at 2,500 RPM.
- **Local Storage Path:** `./Diesel Engine Faults Features Dataset (3500-DEFault)/`
- **File Structure:**
  - 4 MATLAB binary files (`Features_2500RPM_0dB_full.mat`, `15dB`, `30dB`, `60dB`) containing pre-extracted feature tables across noise regimes.
- **Sampling Frequency:** Pre-extracted windowed statistical and spectral feature tables.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.7 `nasa_cmapss`: NASA C-MAPSS Turbofan Degradation Benchmark
- **Internal ID:** `nasa_cmapss`
- **Formal Title:** Turbofan Engine Degradation Simulation Data Set (Commercial Modular Aero-Propulsion System Simulation)
- **Publisher / Research Team:** NASA Prognostics Center of Excellence (PCoE) (A. Saxena, K. Goebel, et al.)
- **Persistent Identifier:** [NASA PCoE Repository](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
- **License / Terms:** NASA Open Data / Public Domain
- **Physical Propulsion Architecture:** 90,000 lbf thrust class commercial turbofan jet engine (numerical thermodynamic simulation in Simulink).
- **Local Storage Path:** `./6. Turbofan Engine Degradation Simulation Data Set/`
- **File Structure:**
  - `train_FD001.txt` through `train_FD004.txt` (160,359 total training rows).
  - `test_FD001.txt` through `test_FD004.txt`.
  - `RUL_FD001.txt` through `RUL_FD004.txt` providing ground-truth remaining useful life.
- **Sampling Frequency:** 1.0 sample per complete flight cycle.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.8 `root_engine_dataset`: SPECTAR Calibrated Flight Replay Scenarios
- **Internal ID:** `root_engine_dataset`
- **Formal Title:** SPECTAR Austro AE330 Calibrated Flight Scenarios & Residual Features
- **Publisher / Research Team:** Project SPECTAR Core Engineering Baseline
- **License / Terms:** Internal SPECTAR Project Asset
- **Physical Propulsion Architecture:** Austro Engine E4P / AE330 4-cylinder turbocharged common-rail diesel (EASA TCDS E.200 Issue 12).
- **Local Storage Path:** `./engine_dataset.csv`, `./engine_health_results.csv`, `./telemetry_*.csv`
- **File Structure:**
  - `engine_dataset.csv` (9,060 rows, 17 columns) covering 6 deterministic flight scenarios at 1.0 Hz.
  - `engine_residual_features.csv` (9,060 rows, 82 residual features).
  - `engine_health_results.csv` (9,060 rows, 112 columns).
  - 6 individual 1,510-second scenario CSVs (`normal`, `misfire`, `high_vibration`, `low_oil_pressure`, `overheating`, `fuel_flow_anomaly`).
- **Sampling Frequency:** Exact 1.0 Hz.
- **Verification Status:** **VERIFIED_PRESENT**.

---

### 3.9 `open_engine_data`: OpenEngineData General Aviation Portal
- **Internal ID:** `open_engine_data`
- **Formal Title:** OpenEngineData Platform (openenginedata.org)
- **Publisher / Research Team:** OpenEngineData Community Initiative
- **Persistent Identifier:** [openenginedata.org](https://openenginedata.org)
- **License / Terms:** Community portal terms; user-uploaded aircraft data
- **Physical Propulsion Architecture:** General aviation piston aircraft equipped with JPI EDM engine monitors.
- **Local Storage Path:** Not downloaded locally.
- **Forensic Audit Findings:**
  1. OpenEngineData provides an offline desktop application (`OED Viewer`) for pilots to view JPI `.DAT` logs.
  2. While pilots can export their individual flights to CSV or ZIP format, the web platform does **not** provide an open, unauthenticated programmatic REST API or bulk public archive of thousands of pre-labeled fleet flights.
  3. Access to community flight logs requires individual user accounts and explicit pilot sharing permissions.
- **Verification Status:** **UNAVAILABLE_FOR_BULK_DOWNLOAD**.
- **Engineering Recommendation:** Retain JPI parser compatibility in `telemetry/parsers/` to allow individual pilot uploads, but rely on Zenodo NGAFID as the primary bulk general aviation flight database.
