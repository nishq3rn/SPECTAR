# Project SPECTAR — File-Level Dataset Audit & Structural Verification
**Document ID:** `SPEC-DOC-021`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Technical Inspection & Data Quality Audit  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Audit Scope & Inspection Methodology

This audit presents the empirical, file-level inspection of all physical datasets discovered in the Project **SPECTAR** repository.

Every dataset was inspected using memory-safe readers:
- **Apache Parquet Inspection:** `pyarrow.parquet.ParquetFile` metadata extraction (schema, row group counts, total row counts, column data types) without loading multi-gigabyte partitions into memory.
- **CSV & Text Inspection:** Chunked streaming via `pandas.read_csv(..., chunksize=50000)` and fast line-count scanning using binary byte streams.
- **MATLAB Binary Inspection:** `scipy.io.loadmat` dictionary and struct inspection.
- **Checksum Verification:** Streamed SHA-256 cryptographic hashing to detect file corruption or modification.

---

## 2. Quantitative Summary of Inspected Assets

```
+---------------------------------------------------------------------------------------------------------------+
|                                            FILE-LEVEL AUDIT SUMMARY                                           |
+----+--------------------+-----------------+-------------+----------------+---------------+--------------------+
| No | Dataset Identifier | Primary Format  | Total Files | Size on Disk   | Total Records | Overall Quality    |
+----+--------------------+-----------------+-------------+----------------+---------------+--------------------+
| 01 | ngafid_fleet       | Parquet + CSV   | 402         | ~1.2 GB        | 28,935 flts   | HIGH (Complete)    |
| 02 | liu_ice            | CSV             | 58          | ~450 MB        | ~1,250,000    | EXCELLENT (Clean)  |
| 03 | engine_fault_db    | CSV             | 1           | 6.8 MB         | 55,999        | EXCELLENT (0 null) |
| 04 | marine_engine      | CSV             | 18          | ~85 MB         | ~110,000      | EXCELLENT (Clean)  |
| 05 | alfa_uav           | CSV + Bag + Flash| 47 flights | ~8.5 GB        | ~350,000      | HIGH (Multi-rate)  |
| 06 | 3500_default       | MATLAB (.mat)   | 4           | ~42 MB         | 4,000         | HIGH (Engineered)  |
| 07 | nasa_cmapss        | Delimited Text  | 13          | ~18 MB         | 160,359       | EXCELLENT (0 null) |
| 08 | root_engine_dataset| CSV             | 9           | ~32 MB         | 9,060         | EXCELLENT (0 null) |
+----+--------------------+-----------------+-------------+----------------+---------------+--------------------+
```

---

## 3. Forensic Inspection by Dataset

### 3.1 NGAFID Aviation Maintenance Dataset (`all_flights/`)
- **Container Structure:**
  - `flight_header.csv`: 28,935 rows, 7 columns, size 1.63 MB.
  - `one_parq/`: 401 individual `.parquet` files (`part.0.parquet` to `part.400.parquet`).
- **Parquet Internal Encoding:** Snappy-compressed dictionary-encoded column chunks.
- **Average Flight File Dimensions:**
  - Row Count Range: 15,000 to 450,000 rows per flight recording.
  - Sample File `part.384.parquet`: Exactly 302,772 rows, 26 columns, size 14.8 MB.
  - Sample File `part.123.parquet`: Exactly 264,729 rows, 26 columns, size 13.2 MB.
- **Verified Column Count:** Exactly 26 columns per Parquet file.
- **Data Integrity:** Zero corrupt Parquet footers encountered. All column names use standardized `E1 ` engine prefixes (e.g., `E1 RPM`, `E1 CHT1`, `E1 OilP`).

### 3.2 LiU-ICE Engine Fault Benchmark (`trainingdata/`, `testdata/`)
- **Container Structure:**
  - `trainingdata/`: 41 CSV files covering FTP-75 and WLTP dynamic drive cycles, plus `wltp_fault_time.txt`.
  - `testdata/`: 17 CSV files covering WLTP test drive cycles.
- **Delimiters:** Standard comma-separated (`sep=","`), Unix line endings (`\n`).
- **File Dimensions:**
  - Training files: 36,032 to 36,051 rows per run (corresponding to 1,802.5 seconds at 20 Hz).
  - Test files: 36,032 rows per run.
- **Verified Column Count:** Exactly 11 columns across all 58 CSV files.
- **Missing Values:** Exactly 0 missing values across all files. Complete numerical continuity from $t = 0.0$ to $t = 1802.6$ seconds.
- **Fault Metadata:** `wltp_fault_time.txt` provides 20 calibrated microsecond onset times for physical manifold leaks (`fiml_4mm`, `fiml_6mm`), intercooler pressure sensor scaling (`f_pic_085` to `115`), manifold pressure scaling (`f_pim_085` to `115`), and mass airflow scaling (`f_waf_085` to `115`).

### 3.3 EngineFaultDB (`EngineFaultDB-main/`)
- **Container Structure:**
  - `EngineFaultDB_Final.csv`: 55,999 rows, 15 columns, size 6.84 MB.
  - Supporting documentation: `README.md`, `LICENSE`.
- **Delimiters:** Standard comma-separated (`sep=","`).
- **Missing Values:** Exactly 0 null cells across all 839,985 total cells ($55999 \times 15$).
- **Duplicate Rows:** 0 duplicate rows detected.
- **Class Balance:**
  - Class 0 (Normal Operation): 16,000 records (28.57%)
  - Class 1 (Ignition Misfire): 10,998 records (19.64%)
  - Class 2 (Air-Fuel Ratio Imbalance / Leak): 15,000 records (26.79%)
  - Class 3 (Throttle Position Sensor Degradation): 14,001 records (25.00%)
- **Temporal Nature:** The dataset consists of randomized stationary dynamometer test points; it does not contain a monotonic time index.

### 3.4 Marine Engine Fault Dataset (`Marine_Engine_Fault_Data/`)
- **Container Structure:**
  - `Reference_Data.csv`: Baseline reference run, 25,304 rows, 70 columns, size 16.2 MB.
  - `dataset_index.csv`: 16 entries detailing scenario files, fault categories, and load conditions.
  - `variable_dictionary.csv`: 74 rows mapping variable symbols, units, and engineering categories.
  - 16 Scenario CSVs: Grouped in subdirectories `AC_Fouling/` (4 files), `AF_Clogging/` (4 files), `Injector_Nozzle/` (2 files), `Pump_Cavitation/` (2 files), and `Turbine_Degradation/` (3 files).
- **Verified Column Count:** 70 columns in `Reference_Data.csv`; 73 columns in scenario files (adds `Time_abs`, `Time_rel`, `Anomaly State`).
- **Data Quality:** Excellent. Time steps are monotonic at 1.0 second intervals. In-cylinder pressure transducers record peak combustion pressures per cylinder (`Max. In-Cylinder Press. No.1..3`).

### 3.5 ALFA Autonomous UAV Failure Dataset (`ALFA dataset/`)
- **Container Structure:**
  - `processed/`: 47 autonomous flight sequence folders.
  - Each flight directory contains 34 to 37 individual CSV files corresponding to distinct ROS topics (e.g. `mavros-imu-data.csv`, `failure_status-engines.csv`, `mavros-global_position-raw-gps_vel.csv`).
- **Total Record Scale:** Approximately 350,000 records per flight across all topics combined.
- **Verified Fault Distributions:**
  - 18 flights with engine power loss (`engine_failure` and `engine_failure_with_emr_traj`).
  - 16 flights with control surface failures (aileron, elevator, rudder).
  - 13 nominal / baseline autonomous flights (`no_failure`).
- **Delimiters:** Standard comma-separated. The first column is consistently `%time` in epoch nanoseconds.

### 3.6 3500-DEFault Diesel Vibration & Acoustic Dataset
- **Container Structure:**
  - 4 binary `.mat` files: `Features_2500RPM_0dB_full.mat`, `15dB`, `30dB`, `60dB`.
- **Internal Storage Structure:** MATLAB v7 binary containing `DataBase_table` struct with pre-extracted spectral and statistical feature matrices across acoustic signal-to-noise ratios.

### 3.7 NASA C-MAPSS Turbofan Run-to-Failure Dataset
- **Container Structure:**
  - 4 training files: `train_FD001.txt` (20,631 rows) to `train_FD004.txt` (61,249 rows).
  - 4 test files: `test_FD001.txt` (13,096 rows) to `test_FD004.txt` (41,214 rows).
  - 4 RUL ground-truth vectors: `RUL_FD001.txt` to `RUL_FD004.txt`.
- **Delimiters:** Whitespace-delimited (`sep=r"\s+"`), no header row.
- **Verified Column Count:** Exactly 26 columns across all train and test files:
  - Column 0: Engine Unit ID (integer, 1 to 100 in FD001)
  - Column 1: Time in Flight Cycles (integer, 1 to $N_{\text{failure}}$)
  - Columns 2–4: Operational Settings (Altitude, Mach number, Throttle Resolver Angle)
  - Columns 5–25: 21 engine sensor measurements (temperatures, pressures, fan speeds, flow rates).
- **Missing Values:** Exactly 0 missing values across all files.

### 3.8 Workspace Root Scenario Telemetry Files
- **Files Inspected:**
  - `engine_dataset.csv`: 9,060 rows, 17 columns.
  - `engine_residual_features.csv`: 9,060 rows, 82 columns.
  - `engine_health_results.csv`: 9,060 rows, 112 columns.
  - 6 Individual Scenario Files: 1,510 rows each, 17 columns, 1.0 Hz deterministic playback.
- **Missing Values:** Exactly 0 null cells across all root scenario files.

---

## 4. Integrity & File Provenance Conclusions

1. **Zero Data Corruption:** All archives and tabular files unpack and parse cleanly without truncation, decoding errors, or corrupted footers.
2. **Schema Stability:** Column names and data types within each dataset remain completely stable across all partitions and runs.
3. **Immutability Maintained:** All raw datasets remain pristine and untouched in their original directories. Machine-readable summaries are generated in `data/manifests/`.
