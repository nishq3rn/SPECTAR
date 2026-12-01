# Project SPECTAR — Dataset-Specific Engineering Limitations Report
**Document ID:** `SPEC-DOC-027`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Scientific Integrity & Boundary Constraints  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Scientific Integrity & Boundary Philosophy

A common failure mode in AI for aerospace engineering is **domain hallucination**—the unverified assumption that a model trained on a surrogate dataset (such as an automotive dynamometer bench or a turbofan simulation) will automatically perform reliably on a certified aero-piston engine flying on an unmanned aerial vehicle at 20,000 feet.

To ensure Project **SPECTAR** remains technically credible, this document explicitly articulates the physical and methodological boundaries of every inspected dataset.

---

## 2. Forensic Limitations by Dataset

### 2.1 NGAFID Aviation Maintenance Dataset (`all_flights/`)

#### What it genuinely provides:
- Over 28,000 genuine general aviation flight sorties with real multi-cylinder thermal readings (`E1 CHT1..4`, `E1 EGT1..4`), lubrication telemetry (`E1 OilT`, `E1 OilP`), and fuel flow across atmospheric flight envelopes.
- Real post-flight maintenance logbook records (`flight_header.csv`) linking flights to maintenance events (`intake gasket leak`, `rocker cover leak`, `engine run rough`, `engine failure`).

#### What it does NOT provide:
- **Zero In-Flight Fault Onset Timestamps:** Maintenance records specify only the date or flight relative to a maintenance shop order (`before_after`, `date_diff`), never the second when a failure initiated.
- **Air-Cooled vs Liquid-Cooled Mismatch:** NGAFID aircraft (Cirrus SR20/22, Cessna 172) utilize air-cooled Lycoming/Continental engines. Their cylinder head temperatures respond heavily to cowl flap settings and airframe pitch angle, whereas the Austro AE330 is liquid-cooled with a thermostatically controlled radiator.
- **Avgas 100LL vs Jet-A1 Diesel:** Spark-ignition combustion dynamics differ from common-rail compression-ignition.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Assuming that a flight marked `before` an intake gasket leak contains an active failure from takeoff to landing.
- *Unsafe:* Using NGAFID CHT cooling response curves directly for Austro AE330 liquid-cooling radiator models.

---

### 2.2 LiU-ICE Engine Fault Benchmark (`trainingdata/`, `testdata/`)

#### What it genuinely provides:
- 58 dynamic test-bench drive cycles at 20.0 Hz with physical manifold air leaks (`wltp_f_iml_4mm`, `6mm`) and calibrated sensor scaling faults (`pic_085..115`, `pim_085..115`, `waf_085..115`).
- Exact microsecond fault onset times in `wltp_fault_time.txt`.
- Highly accurate intake manifold and turbocharger boost pressure dynamics.

#### What it does NOT provide:
- **No Altitude Variation:** Operated exclusively on a sea-level ground test stand ($P_{\text{amb}} \approx 100.7$ kPa, $T_{\text{amb}} \approx 298$ K).
- **Automotive vs Aviation Power Profile:** Operates in WLTP/FTP-75 automotive stop-and-go transient cycles with rapid gear shifts, whereas MALE UAV flight profiles consist of sustained steady-state climb (100% power) and long loiter (50–65% power).
- **No Multi-Cylinder Thermals:** Only records bulk manifold pressure and air mass flow; provides zero individual cylinder CHT or EGT channels.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Assuming automotive transient throttle dynamics represent MALE UAV constant-speed governor behavior.
- *Unsafe:* Using sea-level turbocharger boost pressure values without density altitude correction.

---

### 2.3 EngineFaultDB (`EngineFaultDB-main/`)

#### What it genuinely provides:
- 55,999 records covering spark ignition misfire, air-fuel ratio imbalances, and throttle position sensor degradation.
- Exhaust emission measurements (`CO`, `HC`, `CO2`, `O2`, `Lambda`, `AFR`).

#### What it does NOT provide:
- **No Temporal Time Series:** Stationary, shuffled dynamometer test points; contains no time index.
- **Spark Ignition Specific:** Lambda and misfire mechanics reflect spark plugs and stoichiometric gasoline combustion, whereas the Austro AE330 operates unthrottled lean diesel combustion with high excess air ($\lambda \gg 1.2$).
- **No Turbocharger or Intercooler:** Naturally aspirated 1.4L automotive engine.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Applying gasoline stoichiometric air-fuel ratio thresholds ($\text{AFR} = 14.7$) to the Austro AE330 common-rail diesel engine ($\text{AFR} = 22\text{ to }45$).

---

### 2.4 Marine Engine Fault Dataset (`Marine_Engine_Fault_Data/`)

#### What it genuinely provides:
- Authentic compression-ignition heavy-fuel combustion data, including in-cylinder peak pressures (`Max. In-Cylinder Press. No.1..3`), injector nozzle clogging, air cooler fouling, and pump cavitation.

#### What it does NOT provide:
- **Scale & Speed Discrepancy:** Low-speed marine diesel operating at 400–950 RPM with heavy bunker fuel and massive thermal inertia. The Austro AE330 operates at 3,880 RPM with aviation kerosene (JET A-1).
- **No Altitude / Aviation Envelope:** Stationary marine test bed at sea level.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Directly transferring in-cylinder combustion pressure rise rates ($dP/d\theta$) from a 30-liter marine cylinder to a 2-liter aero-piston cylinder.

---

### 2.5 ALFA Autonomous UAV Failure Dataset (`ALFA dataset/`)

#### What it genuinely provides:
- 47 authentic autonomous fixed-wing UAV flight sequences with in-flight propulsion power losses, control surface jams, and emergency glide trajectories.
- Complete IMU, GPS, and autopilot reaction logs.

#### What it does NOT provide:
- **No Piston Engine Telemetry:** Powered by an electric brushless motor. Contains zero engine temperatures, pressures, fuel flows, or mechanical vibrations.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Claiming that ALFA validates internal combustion piston health monitoring. (It validates **aircraft flight dynamics and Return-To-Base emergency reachability only**).

---

### 2.6 NASA C-MAPSS Turbofan Degradation Dataset

#### What it genuinely provides:
- Gold-standard continuous run-to-failure degradation trajectories for Remaining Useful Life (RUL) algorithm benchmarking.

#### What it does NOT provide:
- **No Piston Engine Physics:** Commercial turbofan jet engine simulation based on continuous Brayton cycle turbomachinery. Contains zero pistons, valves, crankshafts, or reciprocating cylinder thermodynamics.

#### Unsafe Engineering Assumptions:
- *Unsafe:* Advertising C-MAPSS model predictions as validated aero-piston engine health monitoring. (It must be explicitly declared as a **methodological prognostic benchmark**).

---

## 3. Summary of Critical Data Gaps

```
+-------------------------------------------------+---------------------------------------------+----------------------------------------------+
| Documented Empirical Gap                        | Affected Subsystems                         | Resolution Strategy in Phase 3               |
+-------------------------------------------------+---------------------------------------------+----------------------------------------------+
| Austro AE330 High-Altitude In-Cylinder Pressure | Turbocharger boost, peak cylinder stress    | Calibrated 0D/1D MVEM thermodynamic model    |
| Aero-Piston Run-to-Catastrophic-Failure Data   | Long-term RUL degradation forecaster        | Physics-based degradation equations + C-MAPSS|
| Continuous In-Flight Injector Coking Progression| Common rail direct injection (CRDI)         | Marine diesel calibration + synthetic drift  |
| Combined Altitude-Thermal Operating Envelope    | Nacelle cooling, intercooler effectiveness  | Standard Atmosphere (ISA) flight simulations |
+-------------------------------------------------+---------------------------------------------+----------------------------------------------+
```
