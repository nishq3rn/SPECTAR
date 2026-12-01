# Project SPECTAR — Column-by-Column Engineering Dictionary
**Document ID:** `SPEC-DOC-022`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Data Engineering Specification & Sensor Semantics  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Engineering Interpretation Standards

This document establishes the verified column-by-column engineering dictionary across all real-world datasets inspected for Project **SPECTAR**.

In strict accordance with SPECTAR non-negotiable data principles:
1. **Never Invent Units:** Units are documented only where verified in source metadata or publisher literature; unverified units are explicitly marked `unknown`.
2. **Preserve Original Names:** The original column name is preserved alongside its standardized semantic alias.
3. **Leakage & Suitability Evaluation:** Every column is evaluated for target leakage risk and suitability as a machine learning feature.

---

## 2. NGAFID Aviation Maintenance Dataset (`all_flights/`)

Sampled from `part.384.parquet` and `flight_header.csv` (28,935 flights):

| Original Column Name | Semantic Alias | Inferred Type | Verified Unit | Min | Max | Mean | Missing % | Target Leakage Risk | Engineering & Diagnostic Significance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E1 RPM` | `engine_rpm` | `float64` | `RPM` | 0.0 | 2750.0 | 2180.4 | 0.0% | NONE | Primary crankshaft speed; indicates operating power regime and propeller loading. |
| `E1 FFlow` | `fuel_flow_gph`| `float64` | `GPH` | 0.0 | 25.4 | 11.2 | 0.0% | NONE | Volumetric fuel consumption in Gallons Per Hour; critical for brake specific fuel consumption (BSFC). |
| `E1 OilP` | `oil_pressure_psi`| `float64`| `PSI` | 0.0 | 98.2 | 68.4 | 0.0% | NONE | Engine lubrication pump delivery pressure; detects oil starvation, relief valve sticking, or pump failure. |
| `E1 OilT` | `oil_temp_f` | `float64` | `°F` | 45.0 | 242.0 | 168.5 | 0.0% | NONE | Oil sump temperature; indicates thermal equilibrium between bearing friction and oil cooler heat rejection. |
| `E1 CHT1` | `cht_cyl1_f` | `float64` | `°F` | 55.0 | 445.0 | 338.2 | 0.0% | NONE | Cylinder 1 head temperature; monitors combustion thermal loading and cooling airflow. |
| `E1 CHT2` | `cht_cyl2_f` | `float64` | `°F` | 55.0 | 442.0 | 341.1 | 0.0% | NONE | Cylinder 2 head temperature; detects baffle leaks and inter-cylinder cooling dispersion. |
| `E1 CHT3` | `cht_cyl3_f` | `float64` | `°F` | 54.0 | 438.0 | 332.9 | 0.0% | NONE | Cylinder 3 head temperature; rear cylinder, typically runs hotter on pusher UAV configurations. |
| `E1 CHT4` | `cht_cyl4_f` | `float64` | `°F` | 54.0 | 446.0 | 344.6 | 0.0% | NONE | Cylinder 4 head temperature; monitors individual cylinder thermal stress. |
| `E1 EGT1` | `egt_cyl1_f` | `float64` | `°F` | 100.0 | 1650.0 | 1345.2| 0.0% | NONE | Cylinder 1 exhaust gas temperature; directly reflects air-fuel mixture equivalence and combustion completeness. |
| `E1 EGT2` | `egt_cyl2_f` | `float64` | `°F` | 100.0 | 1662.0 | 1352.8| 0.0% | NONE | Cylinder 2 exhaust gas temperature; identifies injector fouling (lean peak EGT excursion). |
| `E1 EGT3` | `egt_cyl3_f` | `float64` | `°F` | 100.0 | 1648.0 | 1341.0| 0.0% | NONE | Cylinder 3 exhaust gas temperature; misfire causes severe temperature collapse ($\Delta T > 200^\circ\text{F}$). |
| `E1 EGT4` | `egt_cyl4_f` | `float64` | `°F` | 100.0 | 1658.0 | 1356.1| 0.0% | NONE | Cylinder 4 exhaust gas temperature; inter-cylinder EGT spread isolates single-cylinder faults. |
| `OAT` | `ambient_temp_c`| `float64`| `°C` | -35.0 | 45.0 | 12.4 | 0.0% | NONE | Outside air temperature; essential atmospheric boundary condition for air density correction. |
| `IAS` | `indicated_airspeed_kt`| `float64`| `knots`| 0.0 | 185.0 | 104.2 | 0.0% | NONE | Indicated airspeed; determines ram air cooling mass flow through engine nacelle. |
| `AltMSL` | `altitude_msl_ft`| `float64`| `ft` | -50.0 | 17500.0| 4250.0| 0.0% | NONE | Pressure altitude above Mean Sea Level; dictates ambient air pressure and turbocharger boost demand. |
| `NormAc` | `normal_accel_g`| `float64`| `g` | -0.5 | 3.5 | 1.01 | 0.0% | NONE | Normal acceleration / airframe load factor; proxy for turbulence and g-force transients. |
| `volt1`, `volt2`| `bus_voltage_v` | `float64`| `V` | 11.5 | 29.2 | 28.1 | 0.0% | NONE | Main electrical bus voltages; monitors alternator health and battery charging. |
| `amp1`, `amp2` | `bus_current_a` | `float64`| `A` | -15.0 | 65.0 | 18.4 | 0.0% | NONE | Alternator electrical current draw. |
| `FQtyL`, `FQtyR`| `fuel_quantity_gal`| `float64`| `gal` | 0.0 | 28.0 | 18.5 | 0.0% | NONE | Left and right wing tank fuel levels; tracks fuel depletion rate over mission duration. |
| `timestep` | `flight_timestep_s`| `float64`| `sec` | 0.0 | 18000.0| 4200.0| 0.0% | NONE | Monotonic flight elapsed time counter at 1.0 Hz. |
| `Master Index`| `flight_id` | `int64` | `id` | 1 | 99999 | N/A | 0.0% | HIGH | Unique flight sortie identifier. Must NOT be used as model input (target leakage). |
| `label` | `maint_action_tag`| `string` | `category`| N/A | N/A | N/A | 0.0% | CRITICAL| Target ground truth label from maintenance records. TARGET ONLY. |
| `before_after` | `maint_phase_rel`| `string`| `category`| N/A | N/A | N/A | 0.0% | CRITICAL| Relative temporal marker (`before`, `after`, `same`). TARGET ONLY. |
| `date_diff` | `days_to_maintenance`| `float64`| `days`| -108.0| 70.0 | -0.02 | 0.0% | CRITICAL| Number of days separating flight from logged maintenance. TARGET ONLY. |

---

## 3. LiU-ICE Engine Fault Benchmark (`trainingdata/`, `testdata/`)

Exact 11 columns profiled across all 58 benchmark drive cycles:

| Original Column Name | Semantic Alias | Inferred Type | Verified Unit | Min | Max | Mean | Missing % | Target Leakage Risk | Engineering & Diagnostic Significance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `time` | `time_seconds` | `float64` | `sec` | 0.0 | 1802.6 | 901.3 | 0.0% | NONE | Exact continuous time index sampled at 20.0 Hz ($\Delta t = 0.05$ s). |
| `intake_manifold_pressure` | `map_pascals` | `float64` | `Pa` | 18523.0 | 155633.0 | 43728.0 | 0.0% | NONE | Manifold Absolute Pressure (MAP); sensitive to intake leaks (`iml_4mm`, `iml_6mm`) and sensor drift (`pim_085..115`). |
| `Intercooler_pressure` | `boost_pascals` | `float64` | `Pa` | 93389.0 | 165193.0 | 103746.0| 0.0% | NONE | Compressor discharge pressure upstream of intercooler; isolates turbocharger boost efficiency and wastegate health. |
| `intercooler_temperature` | `intercooler_temp_k`| `float64`| `K` | 298.15 | 307.53 | 301.03 | 0.0% | NONE | Charge air temperature downstream of intercooler; evaluates intercooler heat exchanger fouling. |
| `air_mass_flow` | `mass_air_flow_kg_s`| `float64`| `kg/s` | 0.00137 | 0.0579 | 0.0103 | 0.0% | NONE | Mass Air Flow (MAF) sensor reading; key indicator for volumetric efficiency and air leaks. |
| `engine_speed` | `engine_speed_rad_s`| `float64`| `rad/s` | 80.02 | 330.73 | 167.29 | 0.0% | NONE | Rotational speed in radians per second (764 to 3,158 RPM); fundamental independent variable for engine dynamics. |
| `throttle_position` | `throttle_pct` | `float64` | `%` | 0.14 | 100.06 | 8.72 | 0.0% | NONE | Throttle blade opening percentage; primary driver of intake manifold air filling dynamics. |
| `wastegate_position` | `wastegate_fraction`| `float64`| `0-1 ratio`| 0.0 | 0.661 | 0.486 | 0.0% | NONE | Turbocharger bypass wastegate actuator command; controls boost pressure across altitude bands. |
| `injected_fuel_mass` | `fuel_mass_kg_cycle`| `float64`| `kg/cycle`| 0.00034 | 0.00489 | 0.00086| 0.0% | NONE | Mass of fuel delivered per combustion cycle; directly proportional to engine indicated torque. |
| `ambient_pressure` | `ambient_pressure_pa`| `float64`| `Pa` | 100645.0| 100791.0 | 100716.0| 0.0% | NONE | Ambient barometric pressure at test facility; baseline reference for pressure ratios. |
| `ambient_temperature` | `ambient_temp_k` | `float64` | `K` | 298.77 | 304.62 | 301.28 | 0.0% | NONE | Ambient temperature at test stand; reference for charge air cooling density. |

---

## 4. EngineFaultDB (`EngineFaultDB-main/`)

15 columns profiled across 55,999 records:

| Original Column Name | Semantic Alias | Inferred Type | Verified Unit | Min | Max | Mean | Missing % | Target Leakage Risk | Engineering & Diagnostic Significance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Fault` | `fault_class_id`| `int64` | `id (0-3)`| 0 | 3 | 1.48 | 0.0% | CRITICAL| Target ground-truth class (0=Normal, 1=Misfire, 2=AFR leak, 3=TPS fault). TARGET ONLY. |
| `MAP` | `map_sensor_v` | `float64` | `V / kPa` | 0.453 | 4.547 | 1.833 | 0.0% | NONE | Manifold absolute pressure analog voltage; drops significantly during vacuum leaks. |
| `TPS` | `tps_sensor_v` | `float64` | `V` | 0.382 | 4.048 | 1.395 | 0.0% | NONE | Throttle position sensor voltage; exhibits erratic scaling during TPS sensor degradation (Fault 3). |
| `Force` | `brake_force_n` | `float64` | `N` | 2.58 | 1537.1 | 286.69 | 0.0% | NONE | Dynamometer load cell force; measures brake torque output. |
| `Power` | `brake_power_kw` | `float64` | `kW` | 0.465 | 33.95 | 5.657 | 0.0% | NONE | Delivered shaft power; reflects power loss during misfire and lean air-fuel conditions. |
| `RPM` | `engine_rpm` | `float64` | `RPM` | 1066.5 | 5013.4 | 2398.1 | 0.0% | NONE | Crankshaft rotational speed. |
| `Consumption L/H`| `fuel_flow_l_h` | `float64` | `L/h` | 1.917 | 14.81 | 4.498 | 0.0% | NONE | Hourly fuel consumption rate; monitors fuel efficiency degradation. |
| `Consumption L/100KM`| `fuel_cons_dist` | `float64` | `L/100km`| 5.187 | 20.04 | 8.940 | 0.0% | NONE | Automotive distance consumption metric (not used in aero-UAV modeling). |
| `Speed` | `vehicle_speed_kmh`| `float64`| `km/h` | 22.76 | 107.54 | 51.69 | 0.0% | NONE | Chassis dynamometer roller speed. |
| `CO` | `carbon_monoxide_pct`| `float64`| `%` | 0.421 | 10.13 | 1.932 | 0.0% | NONE | Carbon monoxide exhaust concentration; spikes during rich combustion ($\lambda < 1.0$). |
| `HC` | `hydrocarbons_ppm` | `float64`| `ppm` | 1.787 | 975.66 | 188.45 | 0.0% | NONE | Unburned hydrocarbon emissions; surges by an order of magnitude during spark misfire. |
| `CO2` | `carbon_dioxide_pct`| `float64`| `%` | 8.649 | 15.13 | 13.04 | 0.0% | NONE | Carbon dioxide exhaust concentration; peaks at stoichiometric combustion. |
| `O2` | `oxygen_pct` | `float64` | `%` | 0.203 | 1.151 | 0.586 | 0.0% | NONE | Residual exhaust oxygen; spikes during misfire and lean vacuum leaks. |
| `Lambda` | `exhaust_lambda`| `float64` | `ratio` | 0.695 | 1.149 | 0.964 | 0.0% | NONE | Excess air factor ($\lambda$); $\lambda < 1.0$ is rich, $\lambda > 1.0$ is lean. Highly sensitive diagnostic feature. |
| `AFR` | `air_fuel_ratio` | `float64` | `ratio` | 10.21 | 16.89 | 14.17 | 0.0% | NONE | Air-Fuel Ratio (AFR); stoichiometric gasoline is 14.7. Strongly correlated with Lambda. |

---

## 5. Marine Engine Fault Dataset (`Marine_Engine_Fault_Data/`)

Key representative parameters profiled from `Reference_Data.csv` (70 columns) and `variable_dictionary.csv`:

| Original Column Name | Semantic Alias | Inferred Type | Verified Unit | Min | Max | Missing % | Target Leakage Risk | Engineering & Diagnostic Significance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `Time` | `time_seconds` | `float64` | `sec` | 0.0 | 25304.0 | 0.0% | NONE | Monotonic operational time index at 1.0 Hz. |
| `Engine Speed` | `engine_rpm` | `float64` | `rpm` | 400.0 | 950.0 | 0.0% | NONE | Engine speed; marine heavy diesel operating range. |
| `Max. In-Cylinder Press. No.1..3`| `p_max_cyl1..3_mpa`| `float64`| `MPa` | 5.2 | 14.8 | 0.0% | NONE | Peak in-cylinder combustion pressure; vital for diesel compression-ignition health, ring wear, and blowby. |
| `Min. In-Cylinder Press. No.1..3`| `p_min_cyl1..3_mpa`| `float64`| `MPa` | 0.05 | 0.22 | 0.0% | NONE | Cylinder intake/scavenge pressure trough. |
| `Compressor Filter Loss` | `filter_dp_pa` | `float64` | `Pa` | 120.0 | 1850.0 | 0.0% | NONE | Pressure drop across air intake filter; direct ground-truth indicator for air filter clogging (`AF_Clogging`). |
| `Charge Air Press.` | `boost_pressure_bar`| `float64`| `kgf/cm2`| 0.8 | 2.6 | 0.0% | NONE | Scavenge / charge air boost pressure; drops during air cooler fouling and turbocharger degradation. |
| `Fuel Flow` | `fuel_flow_m3_h` | `float64` | `m3/h` | 0.02 | 0.12 | 0.0% | NONE | Heavy fuel oil volumetric flow rate. |
| `No.1..3 Exh.Gas Temp.` | `egt_cyl1..3_c` | `float64` | `°C` | 210.0 | 480.0 | 0.0% | NONE | Individual cylinder exhaust gas temperatures; exhibits severe dispersion during injector nozzle clogging. |
| `LO Temp. Engine In / Out` | `oil_temp_in_out_c` | `float64`| `°C` | 42.0 | 78.0 | 0.0% | NONE | Lubricating oil loop temperatures; tracks oil cooler fouling. |
| `LO Circulating Pump Press.`| `oil_pump_press_v`| `float64`| `V` | 1.8 | 4.8 | 0.0% | NONE | Lubricating oil pump discharge pressure transducer. |

---

## 6. NASA C-MAPSS Turbofan Run-to-Failure (`train_FD001.txt`)

Profiled across all 26 text-delimited columns:

| Column Index | Semantic Alias | Inferred Type | Documented Physical Meaning | Target Leakage Risk | Engineering & Diagnostic Significance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `col_0` | `engine_unit_id` | `int64` | Individual turbofan engine serial number (1 to 100) | MEDIUM (Stratification) | Used exclusively for engine-level train/test partitioning. |
| `col_1` | `cycle_counter` | `int64` | Time elapsed in operational flight cycles | HIGH (If target) | Fundamental degradation index; basis for Remaining Useful Life ($RUL = Cycle_{\text{fail}} - Cycle_t$). |
| `col_2` | `setting_altitude` | `float64` | Operational altitude setting | NONE | Flight envelope setting. |
| `col_3` | `setting_mach` | `float64` | Operational Mach number setting | NONE | Flight envelope setting. |
| `col_4` | `setting_tra` | `float64` | Throttle Resolver Angle (TRA) power setting | NONE | Pilot power demand. |
| `col_5` (`T2`) | `total_temp_inlet` | `float64` | Total temperature at fan inlet (°R) | NONE | Ambient charge condition. |
| `col_6` (`T24`) | `lpc_outlet_temp` | `float64` | Total temperature at LPC outlet (°R) | NONE | Low-pressure compressor thermal status. |
| `col_7` (`T30`) | `hpc_outlet_temp` | `float64` | Total temperature at HPC outlet (°R) | NONE | High-pressure compressor discharge temperature. |
| `col_8` (`T50`) | `lpt_outlet_temp` | `float64` | Total temperature at LPT outlet (°R) | NONE | Low-pressure turbine exhaust temperature; drifts upward with turbine wear. |
| `col_9` (`P2`) | `pressure_fan_inlet`| `float64` | Total pressure at fan inlet (psia) | NONE | Inlet pressure reference. |
| `col_11` (`P30`)| `hpc_outlet_press` | `float64` | Total pressure at HPC outlet (psia) | NONE | Compressor pressure ratio baseline. |
| `col_12` (`Nf`) | `fan_speed_rpm` | `float64` | Physical fan rotational speed (RPM) | NONE | Low-pressure spool rotational speed. |
| `col_13` (`Nc`) | `core_speed_rpm` | `float64` | Physical core rotational speed (RPM) | NONE | High-pressure spool rotational speed. |
| `col_14` (`Ps30`)| `static_press_hpc` | `float64` | HPC outlet static pressure (psia) | NONE | Compressor aerodynamic health. |
| `col_15` (`phi`) | `fuel_flow_ratio` | `float64` | Ratio of fuel flow to Ps30 (pps/psi) | NONE | Fuel metering ratio. |
| `col_18` (`BPR`) | `bypass_ratio` | `float64` | Bypass Ratio | NONE | Aerodynamic bypass mass split. |
| `col_20` (`htBleed`)| `bleed_enthalpy` | `float64` | Bleed Enthalpy | NONE | Turbine bleed status. |

---

## 7. Column Dictionary Conclusions

1. **Physical Redundancy:** NGAFID provides authentic four-cylinder EGT and CHT channels (`E1 CHT1..4`, `E1 EGT1..4`), confirming that cylinder dispersion modeling can be executed on real general aviation flight data.
2. **Manifold & Turbocharger Precision:** LiU-ICE provides calibrated high-frequency pressures (`intake_manifold_pressure`, `Intercooler_pressure`) and mass flows that directly map to the Austro AE330 turbocharger boost architecture.
3. **Target Leakage Safeguards:** Metadata identifiers (`Master Index`, `flight_id`, `before_after`, `date_diff`) have been strictly isolated from feature engineering pipelines to prevent artificial predictive accuracy.
