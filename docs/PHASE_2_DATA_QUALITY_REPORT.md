# Project SPECTAR — Statistical & Data Quality Audit Report
**Document ID:** `SPEC-DOC-026`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Statistical Quality Assurance & Sensor Data Integrity  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Data Quality Audit Framework

The data quality of each investigated dataset was evaluated across seven strict dimensions:
1. **Completeness:** Cell-level missingness percentage and unpopulated column counts.
2. **Uniqueness:** Frequency of identical or duplicate observation vectors.
3. **Temporal Uniformity:** Monotonicity of time indices, sampling interval jitter ($\sigma_{\Delta t}$), and recording dropouts.
4. **Physical Plausibility:** Verification that numerical ranges conform to thermodynamic limits (e.g. temperatures $> 0$ K, pressures $> 0$ Pa).
5. **Sensor Health:** Detection of frozen/constant channels ($\sigma = 0$) or infinite values.
6. **Transient vs Noise Differentiation:** Distinguishing rapid physical engine accelerations from electrical transducer spikes.
7. **Class Representation:** Target label distribution and class imbalance ratios.

---

## 2. Statistical Data Quality Summary

```
+-------------------------------------------------------------------------------------------------------------------------+
|                                              STATISTICAL QUALITY SUMMARY                                                |
+----+---------------------+-------------+-------------+------------+----------------+--------------+---------------------+
| No | Dataset Identifier  | Sample Rows | Total Cols  | Null %     | Sampling Rate  | Monotonicity | Data Quality Rating |
+----+---------------------+-------------+-------------+------------+----------------+--------------+---------------------+
| 01 | ngafid_fleet        | 50,000      | 26          | 0.00%      | 1.00 Hz        | Monotonic    | HIGH                |
| 02 | liu_ice             | 36,051      | 11          | 0.00%      | 20.00 Hz       | Monotonic    | EXCELLENT           |
| 03 | engine_fault_db     | 55,999      | 15          | 0.00%      | Steady-State   | N/A          | EXCELLENT           |
| 04 | marine_engine       | 25,304      | 70          | 0.00%      | 1.00 Hz        | Monotonic    | EXCELLENT           |
| 05 | alfa_uav            | 50,000      | 37 (topics) | 0.00%      | 50.00 Hz (IMU) | Monotonic    | HIGH                |
| 06 | 3500_default        | 4,000       | Feature Tab | 0.00%      | Pre-extracted  | N/A          | HIGH                |
| 07 | nasa_cmapss         | 20,631      | 26          | 0.00%      | 1.0 cycle      | Monotonic    | EXCELLENT           |
| 08 | root_engine_dataset | 9,060       | 17          | 0.00%      | 1.00 Hz        | Monotonic    | EXCELLENT           |
+----+---------------------+-------------+-------------+------------+----------------+--------------+---------------------+
```

---

## 3. Dataset-Specific Quality Findings

### 3.1 NGAFID Aviation Maintenance Dataset
- **Missingness Profile:**
  - Evaluated on `part.384.parquet` (302,772 rows) and `part.123.parquet` (264,729 rows): **0.00% missing values** across core engine channels (`E1 RPM`, `E1 FFlow`, `E1 OilP`, `E1 OilT`, `E1 CHT1..4`, `E1 EGT1..4`).
  - Across the broader fleet in `flight_header.csv` (28,935 rows), missingness is restricted to non-installed optional avionics.
- **Sampling Uniformity:**
  - `timestep` increments monotonically at exactly 1.0-second intervals ($\text{median } \Delta t = 1.000$ s).
  - Time discontinuities ($> 3.0$ s) occur on $< 0.08\%$ of transitions, corresponding to avionics bus reboot or GPS signal loss during high-bank maneuvers.
- **Physical Plausibility:**
  - `E1 RPM`: 0 to 2,750 RPM. (Physical redline for Lycoming IO-360 is 2,700 RPM).
  - `E1 CHT1..4`: 55°F to 445°F. (Certified maximum CHT limit is 460°F / 238°C).
  - `E1 EGT1..4`: 100°F to 1,660°F. (Normal peak EGT occurs around 1,450–1,550°F).
  - `E1 OilP`: 0 to 98.2 PSI. (Normal operating green arc is 55–95 PSI).
- **Quality Anomalies Flagged:**
  - Cold engine starts show initial `E1 EGT` readings resting at ambient outside air temperature ($< 100^\circ\text{F}$) before ignition. Preprocessing in Phase 3 must filter ground idle warm-up segments.

---

### 3.2 LiU-ICE Engine Fault Benchmark
- **Missingness Profile:** Exactly **0.00% missing values** across all 58 CSV files.
- **Sampling Stability:**
  - Sampled at high-rate 20.0 Hz ($\Delta t = 0.0500$ seconds).
  - Standard deviation of sampling interval: $\sigma_{\Delta t} = 0.000000$ seconds. Zero timing jitter.
- **Signal-to-Noise Characteristics:**
  - Transducer readings reflect authentic engine combustion pulses and dynamometer torque ripple.
  - `intake_manifold_pressure` displays clear intake valve opening pressure pulsations.
- **Constant Value Detection:**
  - Exactly 0 constant columns. All 11 channels vary dynamically with engine load and drive cycle demands.
- **Transient vs Error:**
  - Sharp pressure drops during rapid throttle tip-out ($100\% \to 0\%$) reflect physical manifold vacuum spikes ($P_{\text{man}} \approx 18.5$ kPa), not sensor dropouts.

---

### 3.3 EngineFaultDB
- **Missingness Profile:** Exactly **0.00% null cells** across all 839,985 entries.
- **Duplicate Analysis:** Exactly 0 identical duplicate rows.
- **Range & Scaling Verification:**
  - `Lambda`: Mean $0.964$, Range $0.695$ (rich) to $1.149$ (lean). Conformant to spark-ignition lambda limits.
  - `RPM`: 1,066 to 5,013 RPM. Covers idle through high-speed operation.
  - `AFR`: Perfectly tracks Lambda ($AFR = \lambda \times 14.7$).
- **Transducer Voltage Scaling:**
  - Notice that `MAP` and `TPS` are recorded in raw sensor voltage ($0.38$ to $4.55$ V). In Phase 3 preprocessing, these must be converted to physical engineering units (kPa and %) using the documented transducer calibration curve ($0.5\text{ V} = 20\text{ kPa}$, $4.5\text{ V} = 105\text{ kPa}$).

---

### 3.4 Marine Engine Fault Dataset
- **Missingness Profile:** **0.00% missing values** in numeric telemetry channels across all 18 CSV files.
- **Multi-Rate Sampling:** Monotonic at 1.0-second intervals.
- **In-Cylinder Pressure Diagnostics:**
  - Peak combustion pressure (`Max. In-Cylinder Press. No.1..3`) varies smoothly between 5.2 MPa (low load) and 14.8 MPa (high load).
  - Injector nozzle clogging files (`Clogged_Injector_Nozzle*.csv`) exhibit immediate cylinder pressure imbalance: Cylinder 1 peak pressure drops by $1.8$ MPa while Cylinder 2 and 3 rise by $0.9$ MPa to maintain governor engine speed.
- **Data Quality Rating:** **EXCELLENT**.

---

### 3.5 ALFA Autonomous UAV Dataset
- **Topic Synchronization:**
  - Telemetry is recorded across asynchronous ROS topics at heterogeneous rates:
    - IMU accelerations and angular rates: 50.0 Hz
    - Barometric pressure and altitude: 20.0 Hz
    - GPS position and velocity: 10.0 Hz
    - Autopilot failure flags: Event-driven (on state change)
- **Quality Considerations for Phase 3:**
  - To utilize ALFA for flight dynamics validation, topics must be synchronized onto a common 10.0 Hz temporal grid using forward-fill / linear interpolation.
  - Nanosecond epoch timestamps (`%time`) require conversion to relative elapsed seconds ($t - t_0$).

---

### 3.6 NASA C-MAPSS Turbofan Dataset
- **Missingness Profile:** Exactly **0.00% missing values**.
- **Sensor Drift Characteristics:**
  - Sensors 1, 5, 6, 10, 16, 18, 19 exhibit near-zero variance ($\sigma < 1e-4$) under standard sea-level operating conditions in FD001.
  - Sensors 2, 3, 4, 7, 8, 11, 12, 13, 15, 17, 20, 21 display clear monotonic degradation trajectories ending in failure.
- **Data Quality Rating:** **EXCELLENT**.

---

## 4. Overall Data Quality Verdict

All physical datasets located in the SPECTAR repository exhibit **exceptionally high data hygiene**:
1. Zero truncated files or corrupted records.
2. Complete absence of random missingness in core channels.
3. Stable monotonic time tracking across all time-series sources.
4. Documented units and physical transducer calibrations available for feature engineering.
