# Project SPECTAR — Dataset-Specific Preprocessing Configurations
**Document ID:** `SPEC-DOC-032`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Configuration Registry & Parameter Specification  
**Revision:** `1.0.0`  
**Author:** Propulsion Data Engineering Specialist  
**Date:** `2026-11-16`  
**Status:** `ACTIVE SPECIFICATION`

---

## 1. Overview & Configuration Architecture

Project SPECTAR mandates that data preprocessing parameters must never be hardcoded into processing scripts. All sampling intervals, physical plausibility limits, unit conversion mappings, missingness tolerances, and partitioning rules are declared as machine-readable JSON configuration files located under `ml/preprocessing/configs/`.

Every dataset has an independent configuration schema ensuring reproducibility, traceability, and version-controlled configuration changes.

---

## 2. Configuration Profiles by Dataset

### 2.1. NGAFID Fleet Telemetry (`ngafid_fleet_config.json`)
- **Evidentiary Tier:** `TIER_1_AEROSPACE_FLIGHT_REALITY`
- **Nominal Sampling Rate:** `1.0 Hz`
- **Timestamp Column:** `timestep` (relative elapsed seconds within flight)
- **Grouping Key:** `flight_id` (individual aircraft sortie)
- **Monitored Channels:**
  - `E1 RPM` -> `engine_rpm` (RPM, plausibility: 0 - 3500)
  - `E1 CHT1..4` -> `cht_1..4_c` (°F to °C: $(x-32) \times 5/9$, plausibility: 0 - 260 °C)
  - `E1 EGT1..4` -> `egt_1..4_c` (°F to °C: $(x-32) \times 5/9$, plausibility: 0 - 950 °C)
  - `E1 OilP` -> `oil_pressure_bar` (PSI to bar: $x \times 0.0689476$, plausibility: 0 - 8 bar)
  - `E1 OilT` -> `oil_temperature_c` (°F to °C: $(x-32) \times 5/9$, plausibility: 0 - 140 °C)
  - `E1 FFlow` -> `fuel_flow_lph` (GPH to L/h: $x \times 3.78541$)
  - `IAS` -> `ias_mps` (knots / mph to m/s)
  - `AltMSL` -> `altitude_m` (feet to meters)
- **Missingness Policy:** Forward fill with max causal gap of 5 samples (5.0s), generate binary missing indicator `_isna`.
- **Split Strategy:** `group_by_flight` (Train: 70%, Val: 15%, Test: 15%).

### 2.2. LiU-ICE Engine Dyno Benchmark (`liu_ice_config.json`)
- **Evidentiary Tier:** `TIER_2_GROUND_BENCH_TESTING`
- **Nominal Sampling Rate:** `20.0 Hz` ($\Delta t = 0.05\,\text{s}$)
- **Timestamp Column:** `t` (seconds from cycle start)
- **Grouping Key:** `cycle_run_id` (individual WLTP or steady dynamometer cycle)
- **Monitored Channels:**
  - `w_ice` -> `engine_rpm` (rad/s to RPM: $x \times 60 / (2\pi)$)
  - `p_im` -> `manifold_pressure_bar` (Pa to bar: $x / 100000$)
  - `p_em` -> `exhaust_pressure_bar` (Pa to bar: $x / 100000$)
  - `p_ic` -> `intercooler_pressure_bar` (Pa to bar: $x / 100000$)
  - `T_im` -> `manifold_temp_c` (K to °C: $x - 273.15$)
- **Derived Physical Channels:**
  - `boost_pressure_ratio`: $p_{ic} / p_{im}$
  - `manifold_pressure_drop`: $p_{ic} - p_{im}$
- **Fault Ground Truth Synchronization:** Sourced from `trainingdata/wltp_fault_time.txt`, identifying exact sub-second fault onset timestamps.
- **Split Strategy:** `group_by_cycle` (Train: 70%, Val: 15%, Test: 15%).

### 2.3. Marine Engine Fault Data (`marine_engine_config.json`)
- **Evidentiary Tier:** `TIER_2_GROUND_BENCH_TESTING`
- **Nominal Sampling Rate:** `1.0 Hz`
- **Timestamp Column:** `Time` / `Time_rel` (seconds)
- **Grouping Key:** `scenario_file` (baseline vs discrete component degradation runs)
- **Header Parsing Rule:** `skiprows=[1, 2]` to skip original symbol row and unit row.
- **Monitored Channels:**
  - `Engine Speed` -> `engine_rpm` (RPM)
  - `Max. In-Cylinder Press. No.1..3` -> `cyl_1..3_pmax_bar` (MPa to bar: $x \times 10.0$)
  - `Compressor Filter Loss` -> `filter_loss_pa` (Pa)
  - `Charge Air Press.` -> `charge_air_bar` (bar)
  - `Fuel Flow` -> `fuel_flow_lph` ($m^3/h$ to L/h: $x \times 1000.0$)
- **Split Strategy:** `group_by_scenario` (Train: 70%, Val: 15%, Test: 15%).

### 2.4. Engine Fault DB (`engine_fault_db_config.json`)
- **Evidentiary Tier:** `TIER_2_GROUND_BENCH_TESTING`
- **Nominal Sampling Rate:** Stationary operating points (non-temporal sequence)
- **Timestamp Column:** `record_index` (sequential observation ID)
- **Grouping Key:** `stratified_fault_code` (`raw_fault_code`)
- **Monitored Channels:**
  - `RPM` -> `engine_rpm` (RPM)
  - `TPS` -> `tps_pct` (0 - 5V converted to 0 - 100%)
  - `MAP` -> `manifold_pressure_bar` (0 - 5V converted to bar)
  - `Power` -> `engine_power_hp` (HP)
  - `Force` -> `engine_force_n` (N)
- **Fault Class Mapping:**
  - `0`: `NOMINAL` (`is_anomaly = 0`)
  - `1`: `RICH_MIXTURE` (`is_anomaly = 1`)
  - `2`: `LEAN_MIXTURE` (`is_anomaly = 1`)
  - `3`: `LOW_VOLTAGE_IGNITION` (`is_anomaly = 1`)
- **Split Strategy:** `stratified_split` preserving class balance across train, val, and test partitions.

### 2.5. NASA C-MAPSS Turbofan Benchmark (`nasa_cmapss_config.json`)
- **Evidentiary Tier:** `TIER_METHODOLOGICAL_BENCHMARK`
- **Nominal Sampling Rate:** `1.0 cycle/step`
- **Timestamp Column:** `time_cycles` (discrete mission cycles)
- **Grouping Key:** `unit_number` (distinct engine serial identifier)
- **Monitored Channels:**
  - `s2` -> `t24_c` (°R to °C: $(x - 491.67) \times 5/9$)
  - `s3` -> `t30_c` (°R to °C)
  - `s4` -> `t50_c` (°R to °C)
  - `s7` -> `p30_bar` (psia to bar: $x \times 0.0689476$)
  - `s8` -> `fan_rpm` (RPM)
  - `s9` -> `core_rpm` (RPM)
- **RUL Target Formulation:** Piecewise linear RUL capped at $RUL_{max} = 125$ cycles:
  $$\text{RUL}(t) = \min(125.0, \max(t_{cycle}) - t_{cycle})$$
- **Split Strategy:** `group_by_unit_number` (Train: 70%, Val: 15%, Test: 15%).

### 2.6. ALFA UAV Autonomous Flight Dataset (`alfa_uav_config.json`)
- **Evidentiary Tier:** `TIER_METHODOLOGICAL_BENCHMARK`
- **Nominal Sampling Rate:** Subsampled from ROS topic (50 Hz downsampled 10x to 5.0 Hz)
- **Timestamp Column:** `%time` (converted from nanoseconds to elapsed seconds)
- **Grouping Key:** `flight_sequence_id` (individual flight sortie)
- **Monitored Channels:**
  - `field.linear_acceleration.x, y, z` -> `imu_accel_norm_g`:
    $$a_{norm} = \frac{\sqrt{a_x^2 + a_y^2 + a_z^2}}{9.80665}$$
- **Fault Class Mapping:**
  - Contains `engine_failure` in sequence name: `IN_FLIGHT_ENGINE_FAILURE` (`is_anomaly = 1`)
  - Otherwise: `NOMINAL_FLIGHT` (`is_anomaly = 0`)
- **Split Strategy:** `group_by_flight_sequence_id` (Train: 70%, Val: 15%, Test: 15%).

### 2.7. Root Austro AE330 Replay Dataset (`root_engine_dataset_config.json`)
- **Evidentiary Tier:** `TIER_3_SIMULATION_EVIDENCE`
- **Nominal Sampling Rate:** `1.0 Hz`
- **Timestamp Column:** `timestamp` (ISO 8601 parsed to elapsed seconds)
- **Grouping Key:** `fault_type`
- **Monitored Channels:**
  - `rpm` -> `engine_rpm` (0 - 4200 RPM)
  - `cht_c` -> `cht_c` (0 - 270 °C)
  - `egt_c` -> `egt_c` (0 - 1000 °C)
  - `oil_pressure_bar` -> `oil_pressure_bar` (0 - 9 bar)
  - `oil_temperature_c` -> `oil_temperature_c` (0 - 150 °C)
  - `fuel_flow_l_h` -> `fuel_flow_lph` (0 - 50 L/h)
  - `vibration_g` -> `vibration_g` (0 - 10 g)
- **Split Strategy:** `stratified_split` across fault types (`normal`, `high_vibration`, `low_oil_pressure`, `misfire`, `overheating`).

---

## 3. Configuration Registry Export

The master preprocessing execution records all active configurations into `data/manifests/preprocessing_config_registry.csv` with fields:
`dataset_id`, `dataset_name`, `evidentiary_tier`, `nominal_sampling_rate_hz`, `grouping_key`, `timestamp_column`.
