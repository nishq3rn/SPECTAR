# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Sensor Semantic Mapping & Universal Channel Standardisation
**Document ID:** `SPEC-DOC-055`  
**Classification:** Aerospace Systems Data Architecture Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/semantic_mapping.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Mapping Philosophy

In aerospace telemetry systems, engine data arrives from disparate ground testbenches, commercial flight data monitoring systems (FDM/FOQA), onboard FADEC engine control units, and simulation environments. These sources use divergent channel naming conventions, engineering units, sampling rates, and sensor topologies.

For example, engine rotational speed is designated as:
- `E1 RPM` in FAA general aviation fleet monitoring (`ngafid_fleet`).
- `rpm` in the processed root telemetry dataset (`root_engine_dataset`).
- `engine_speed` in dynamometer testbench recordings (`liu_ice`).
- `RPM` in transient automotive fault recordings (`engine_fault_db`).
- `Engine Speed` in marine propulsion logging (`marine_engine`).
- `engine_rpm` in the certified Austro AE330 digital twin simulation (`synthetic_ae330`).

Attempting to force source datasets into a single destructive schema removes historical traceability and causes software brittleness. The **SPECTAR Sensor Semantic Mapping Layer** (`SensorSemanticMapper`) solves this challenge through a non-destructive alias architecture:

```
+----------------------------------------------------------------------------------------------------+
|                                SENSOR SEMANTIC MAPPING ARCHITECTURE                                |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  Source Column (Immutable)         SensorSemanticMapper                 Standardized Semantic View |
|  -------------------------         --------------------                 -------------------------- |
|  "E1 RPM" (NGAFID)          -->    Maps to:                             "engine_speed_rpm"         |
|  "rpm" (Root Dataset)       -->    engine_speed_rpm (RPM)               (Used by feature           |
|  "engine_speed" (Liu ICE)   -->                                         extractors & AI models)    |
|                                                                                                    |
|  "E1 CHT1" (NGAFID)         -->    Maps to:                             "cht_1_c"                  |
|  "cht_c" (Root Dataset)     -->    cht_avg_c (°C)                       "cht_avg_c"                |
|                                                                                                    |
|  "E1 FFlow" (NGAFID)        -->    Maps to:                             "fuel_flow_lph"            |
|  "Consumption L/H"          -->    fuel_flow_lph (L/h)                                             |
|                                                                                                    |
|  "E1 OilP" (NGAFID)         -->    Maps to:                             "oil_pressure_bar"         |
|  "LO Pump Press" (Marine)   -->    oil_pressure_bar (bar)                                          |
|                                                                                                    |
|  Original columns REMAIN in DataFrame alongside standardized semantic aliases.                     |
|  Full bidirectional lookup supported: Semantic <-> Source Column.                                  |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Universal Semantic Dictionary

The table below details the canonical semantic definitions used across the SPECTAR platform:

| Canonical Semantic Identifier | Physical Meaning | Engineering Unit | Physical Dimension | Austro AE330 Transducer Type | Real-Time In-Flight Sensor? |
| :--- | :--- | :---: | :---: | :--- | :---: |
| `engine_speed_rpm` | Crankshaft angular speed | $\text{RPM}$ | Angular Velocity $[\text{T}^{-1}]$ | Hall-effect reluctor wheel | **YES** |
| `manifold_pressure_bar` | Intake manifold absolute air pressure (MAP) | $\text{bar}$ | Pressure $[\text{M L}^{-1} \text{T}^{-2}]$ | Piezoresistive boost sensor | **YES** |
| `throttle_pct` | Power lever / FADEC throttle demand | $\%$ | Dimensionless ratio | Dual redundant potentiometers | **YES** |
| `engine_load_pct` | Relative brake torque demand | $\%$ | Dimensionless ratio | FADEC computed state | **YES** |
| `fuel_flow_lph` | Volumetric fuel consumption rate | $\text{L/h}$ | Volumetric flow $[\text{L}^3 \text{T}^{-1}]$ | Pelton turbine / FADEC injection | **YES** |
| `oil_temperature_c` | Lubricating oil sump temperature | $^\circ\text{C}$ | Temperature $[\Theta]$ | PT100 / Thermistor probe | **YES** |
| `oil_pressure_bar` | Main lubrication gallery gauge pressure | $\text{bar}$ | Pressure $[\text{M L}^{-1} \text{T}^{-2}]$ | Strain-gauge diaphragm | **YES** |
| `coolant_temperature_c` | Cylinder head cooling jacket temperature | $^\circ\text{C}$ | Temperature $[\Theta]$ | NTC thermistor probe | **YES** |
| `cht_avg_c` | Average cylinder head metal temperature | $^\circ\text{C}$ | Temperature $[\Theta]$ | K-type thermocouples | **YES** |
| `cht_1_c` .. `cht_4_c` | Per-cylinder head temperatures | $^\circ\text{C}$ | Temperature $[\Theta]$ | K-type thermocouples | **YES** |
| `egt_avg_c` | Average exhaust gas temperature | $^\circ\text{C}$ | Temperature $[\Theta]$ | Exposed-junction K-type | **YES** |
| `egt_1_c` .. `egt_4_c` | Per-cylinder exhaust runner temperatures | $^\circ\text{C}$ | Temperature $[\Theta]$ | Exposed-junction K-type | **YES** |
| `ambient_pressure_bar` | Barometric ambient pressure | $\text{bar}$ | Pressure $[\text{M L}^{-1} \text{T}^{-2}]$ | Air data computer (ADC) | **YES** |
| `ambient_temperature_c`| Outside air temperature (OAT) | $^\circ\text{C}$ | Temperature $[\Theta]$ | Total air temperature probe | **YES** |
| `altitude_m` | Geopotential pressure altitude | $\text{m}$ | Length $[\text{L}]$ | Barometric static altimeter | **YES** |
| `vibration_g` | Engine crankcase structural vibration | $g$ ($9.81\,\text{m/s}^2$) | Acceleration $[\text{L} \text{T}^{-2}]$ | Piezoelectric accelerometer | High Freq |
| `brake_power_kw` | Mechanical shaft power output | $\text{kW}$ | Power $[\text{M L}^2 \text{T}^{-3}]$ | Dynamometer / Torque meter | Testbench/Sim |
| `power_reserve_kw` | Surplus power above level flight demand | $\text{kW}$ | Power $[\text{M L}^2 \text{T}^{-3}]$ | Avionics digital twin state | Synthetic/Twin |

---

### 3. Source-Specific Mapping Matrix

The mapping matrix across all audited datasets is summarized below:

#### 3.1 NGAFID Fleet Monitoring (`ngafid_fleet`)
- Domain: General Aviation Cirrus SR20/SR22 (Continental/Lycoming air-cooled piston).
- Sampling: $1.0\,\text{Hz}$ continuous in-flight FOQA records.
- Crosswalk:
  - `E1 RPM` $\rightarrow$ `engine_speed_rpm`
  - `E1 FFlow` $\rightarrow$ `fuel_flow_lph` (converted from GPH in Phase 3)
  - `E1 OilT` $\rightarrow$ `oil_temperature_c` (converted from °F in Phase 3)
  - `E1 OilP` $\rightarrow$ `oil_pressure_bar` (converted from PSI in Phase 3)
  - `E1 CHT1` .. `E1 CHT4` $\rightarrow$ `cht_1_c` .. `cht_4_c`
  - `E1 EGT1` .. `E1 EGT4` $\rightarrow$ `egt_1_c` .. `egt_4_c`
  - `AltMSL` $\rightarrow$ `altitude_m` (converted from ft in Phase 3)
  - `OAT` $\rightarrow$ `ambient_temperature_c` (converted from °F in Phase 3)

#### 3.2 Root Engine Dataset (`root_engine_dataset`)
- Domain: Piston Engine Diagnostic Telemetry.
- Crosswalk:
  - `rpm` $\rightarrow$ `engine_speed_rpm`
  - `throttle_percent` $\rightarrow$ `throttle_pct`
  - `engine_load_percent` $\rightarrow$ `engine_load_pct`
  - `cht_c` $\rightarrow$ `cht_avg_c`
  - `egt_c` $\rightarrow$ `egt_avg_c`
  - `oil_pressure_bar` $\rightarrow$ `oil_pressure_bar`
  - `fuel_flow_lph` $\rightarrow$ `fuel_flow_lph`
  - `vibration_g` $\rightarrow$ `vibration_g`

#### 3.3 Liu ICE Engine Research (`liu_ice`)
- Domain: Stationary 3-Cylinder Gasoline Testbench.
- Crosswalk:
  - `engine_speed` $\rightarrow$ `engine_speed_rpm`
  - `throttle_position` $\rightarrow$ `throttle_pct`
  - `intake_manifold_pressure` $\rightarrow$ `manifold_pressure_bar` (converted from kPa)
  - `injected_fuel_mass` $\rightarrow$ `fuel_flow_lph` (derived per cycle)

#### 3.4 Engine Fault Database (`engine_fault_db`)
- Domain: Automotive Piston Engine Fault Testbed.
- Crosswalk:
  - `RPM` $\rightarrow$ `engine_speed_rpm`
  - `TPS` $\rightarrow$ `throttle_pct`
  - `MAP` $\rightarrow$ `manifold_pressure_bar`
  - `Consumption L/H` $\rightarrow$ `fuel_flow_lph`
  - `Power` $\rightarrow$ `brake_power_kw`

#### 3.5 Marine Propulsion Diesel (`marine_engine`)
- Domain: Heavy High-Speed Marine Diesel Engine (Strictly isolated from aero-observer).
- Crosswalk:
  - `Engine Speed` $\rightarrow$ `engine_speed_rpm`
  - `Charge Air Press.` $\rightarrow$ `manifold_pressure_bar`
  - `Fuel Flow` $\rightarrow$ `fuel_flow_lph`
  - `LO Pump Press` $\rightarrow$ `oil_pressure_bar`

#### 3.6 Austro AE330 Synthetic Simulation (`synthetic_ae330`)
- Domain: EASA-Certified Aero-Piston Propulsion System.
- Sampling: $1.0\,\text{Hz}$ - $10.0\,\text{Hz}$ 102 channels.
- Crosswalk:
  - `engine_rpm` $\rightarrow$ `engine_speed_rpm`
  - `throttle_pct` $\rightarrow$ `throttle_pct`
  - `manifold_pressure_bar` $\rightarrow$ `manifold_pressure_bar`
  - `fuel_flow_lph` $\rightarrow$ `fuel_flow_lph`
  - `oil_temperature_c` $\rightarrow$ `oil_temperature_c`
  - `oil_pressure_bar` $\rightarrow$ `oil_pressure_bar`
  - `coolant_temperature_c` $\rightarrow$ `coolant_temperature_c`
  - `cht_avg_c` $\rightarrow$ `cht_avg_c`
  - `cht_cyl1_c` .. `cht_cyl4_c` $\rightarrow$ `cht_1_c` .. `cht_4_c`
  - `egt_avg_c` $\rightarrow$ `egt_avg_c`
  - `egt_cyl1_c` .. `egt_cyl4_c` $\rightarrow$ `egt_1_c` .. `egt_4_c`
  - `brake_power_kw` $\rightarrow$ `brake_power_kw`
  - `power_reserve_kw` $\rightarrow$ `power_reserve_kw`

---

### 4. Implementation & Verification Contracts

The `SensorSemanticMapper` class provides programmatic access to this mapping layer:
1. `get_semantic_mapping(dataset_id)`: Returns dictionary `{source_col: semantic_name}`.
2. `get_source_column(dataset_id, semantic_name)`: Returns the source column corresponding to a semantic target.
3. `create_semantic_view(df, dataset_id)`: Appends standardized semantic columns alongside existing source columns, guaranteeing that no source column is dropped or mutated.
4. `export_manifest()`: Compiles the full crosswalk into [semantic_feature_mapping.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/semantic_feature_mapping.csv).

All mapping operations are tested and verified in `tests/ml/features/test_feature_engineering.py`.
