# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 4 Deliverable 8: Synthetic Data Schema & Storage Architecture
**Document ID:** `SPEC-DOC-049`  
**Classification:** Proprietary / Data Engineering & Schema Standards  
**Dataset Location:** `data/synthetic/<scenario_id>/`  
**Status:** Approved / Model Implemented

---

### 1. Storage Architecture & Directory Layout

To prevent accidental mixing of simulated measurements with audited real-world flight data, SPECTAR enforces strict directory-level isolation:
- `data/raw/`: Strictly read-only raw real datasets from Phase 2.
- `data/processed/`: Standardized, preprocessed real datasets from Phase 3.
- `data/synthetic/`: Strictly isolated synthetic datasets generated in Phase 4.
- `data/manifests/`: Machine-readable CSV manifests tracking all datasets, parameters, and simulations.

Each synthetic scenario is archived in its own dedicated subfolder containing both an Apache Parquet binary file (for high-performance analytical queries and ML training) and an RFC 4180 compliant CSV file (for human auditability and spreadsheet verification):

```
data/synthetic/
├── SCENARIO_01_NOMINAL_FLIGHT/
│   ├── scenario_01_nominal_flight.parquet  (1.40 MB)
│   ├── scenario_01_nominal_flight.csv      (4.51 MB)
│   └── scenario_01_nominal_flight_metadata.json
├── SCENARIO_02_HIGH_ALTITUDE_LOITER/
│   ├── scenario_02_high_altitude_loiter.parquet (0.30 MB)
│   ├── scenario_02_high_altitude_loiter.csv     (2.99 MB)
│   └── scenario_02_high_altitude_loiter_metadata.json
├── ...
└── SCENARIO_09_EGT_SENSOR_DRIFT/
    ├── scenario_09_egt_sensor_drift.parquet (0.29 MB)
    ├── scenario_09_egt_sensor_drift.csv     (2.66 MB)
    └── scenario_09_egt_sensor_drift_metadata.json
```

---

### 2. Column Structure & Channel Categorization

Every row in the synthetic dataset contains exactly **102 columns**, divided into three distinct logical blocks:

```mermaid
flowchart TD
    Row["Synthetic Data Record (102 Columns)"] --> Block1["Block 1: Provenance & Metadata (11 Columns)<br/>is_synthetic, scenario_id, engine_model, time_sec, is_anomaly, etc."]
    Row --> Block2["Block 2: Measured Telemetry Channels (45 Columns)<br/>Noisy, quantized sensor observations as seen by avionics"]
    Row --> Block3["Block 3: Physical Ground Truth Channels (46 Columns)<br/>Exact internal thermodynamic/mechanical states with `_gt` suffix"]
```

---

### 3. Exhaustive Synthetic Channel Catalog

#### Block 1: Provenance & Run Metadata (11 Columns)
| Column Name | Data Type | Physical Meaning / Purpose | Example Value |
| :--- | :--- | :--- | :--- |
| `is_synthetic` | `int64` | Binary flag identifying synthetic origin (strictly `1`) | `1` |
| `provenance_category` | `string` | Classification category in SPECTAR data hierarchy | `SYNTHETIC_FAULT_SCENARIOS` |
| `simulation_id` | `string` | Unique run identifier incorporating scenario and seed | `SIM_SCENARIO_01_42` |
| `scenario_id` | `string` | Scenario identifier matching official registry | `SCENARIO_01_NOMINAL_FLIGHT` |
| `engine_model` | `string` | Reference engine type definition | `Austro Engine E4P / AE330` |
| `model_version` | `string` | Simulation codebase version | `1.0.0` |
| `random_seed` | `int64` | PRNG seed used for stochastic noise reproducibility | `42` |
| `time_sec` | `float64` | Continuous simulation mission elapsed time in seconds | `120.0` |
| `timestep_dt_sec` | `float64` | Dynamic integration step size ($\Delta t$) | `1.0` |
| `is_anomaly` | `int64` | Binary label indicating active injected fault state | `0` or `1` |
| `fault_label` | `string` | Categorical fault identification string | `NOMINAL` or `INJECTOR_COKING_1` |

#### Block 2: Measured Telemetry Channels (45 Columns)
These columns represent observed sensor values after passing through transducer noise, quantization, and potential sensor fault stages:

| Column Group | Channel Names | Units | Transducer Mechanism |
| :--- | :--- | :--- | :--- |
| **Environmental** | `altitude_m`, `altitude_ft`, `ambient_temp_c`, `ambient_pressure_bar`, `air_density_kg_m3`, `indicated_airspeed_mps` | m, ft, °C, bar, kg/m³, m/s | Air Data Computer (ADC) & Pitot-Static |
| **Control Inputs** | `throttle_pct` | % | Power Lever Angle (PLA) Resolver |
| **Engine Speed** | `engine_rpm`, `propeller_rpm`, `turbo_speed_rpm` | RPM | Reluctance Magnetic Pickups & Hall Sensors |
| **Intake Air System**| `manifold_pressure_bar`, `manifold_temp_c`, `mass_air_flow_kg_s`, `volumetric_efficiency` | bar, °C, kg/s, ratio | Piezoresistive MAP, RTD MAT, Hot-Film MAF |
| **Fuel System** | `fuel_flow_lph`, `fuel_mass_flow_kg_s`, `u_f_mg_per_cyl`, `lambda_ratio` | L/h, kg/s, mg/cyl, ratio | Turbine flowmeter & FADEC injector pulse timer |
| **Mechanical Work** | `indicated_torque_nm`, `brake_torque_nm`, `brake_power_kw`, `brake_power_hp`, `imep_bar`, `bmep_bar`, `bsfc_g_per_kwh`, `mechanical_efficiency` | N.m, N.m, kW, hp, bar, bar, g/kWh, ratio | Flywheel torque sensor & FADEC power estimate |
| **Aerodynamics** | `thrust_newtons`, `power_required_kw`, `power_reserve_kw`, `max_climb_rate_fpm` | N, kW, kW, ft/min | Airframe performance computer |
| **Exhaust Gas Temp**| `egt_avg_c`, `egt_1_c`, `egt_2_c`, `egt_3_c`, `egt_4_c` | °C | Inconel-sheathed Type K thermocouples |
| **Cylinder Head Temp**| `cht_avg_c`, `cht_1_c`, `cht_2_c`, `cht_3_c`, `cht_4_c` | °C | Type K spark plug gasket thermocouples |
| **Cooling & Lube** | `coolant_temp_c`, `oil_temperature_c`, `oil_pressure_bar`, `oil_viscosity_pa_s`, `vibration_g` | °C, °C, bar, Pa.s, g | Thermistors, strain gauges, and accelerometers |

#### Block 3: Physical Ground Truth Channels (46 Columns)
These columns mirror the measured telemetry channels with the `_gt` suffix, containing the uncorrupted continuous internal states calculated directly by the physics differential and algebraic solvers:
- `engine_rpm_gt`, `propeller_rpm_gt`, `turbo_speed_rpm_gt`
- `manifold_pressure_bar_gt`, `manifold_temp_c_gt`, `mass_air_flow_kg_s_gt`
- `fuel_flow_lph_gt`, `fuel_mass_flow_kg_s_gt`, `lambda_ratio_gt`
- `indicated_torque_nm_gt`, `brake_torque_nm_gt`, `brake_power_kw_gt`, `brake_power_hp_gt`
- `egt_avg_c_gt`, `egt_1_c_gt`, `egt_2_c_gt`, `egt_3_c_gt`, `egt_4_c_gt`
- `cht_avg_c_gt`, `cht_1_c_gt`, `cht_2_c_gt`, `cht_3_c_gt`, `cht_4_c_gt`
- `coolant_temp_c_gt`, `oil_temperature_c_gt`, `oil_pressure_bar_gt`, `oil_viscosity_pa_s_gt`
- `thrust_newtons_gt`, `power_required_kw_gt`, `power_reserve_kw_gt`, `max_climb_rate_fpm_gt`
- `omega_rad_s_gt` (Crankshaft angular velocity in radians per second)

---

### 4. Manifest Registration & Versioning

All synthetic scenario datasets are registered in `data/manifests/synthetic_dataset_registry.csv` and `data/manifests/simulation_execution_registry.csv`, detailing record counts, file sizes, execution status, and scenario metadata.
