# Project SPECTAR — Engine Domain & Dataset Compatibility Analysis
**Document ID:** `SPEC-DOC-024`  
**Phase:** `Phase 2: Real Dataset Discovery, Inspection, & Engineering Audit`  
**Classification:** Aerospace Thermodynamics & Cross-Domain Methodology  
**Revision:** `1.0.0`  
**Date of Audit:** `2026-11-16`

---

## 1. Physical Propulsion Domain Analysis

Project **SPECTAR** targets the **Austro Engine E4P / AE330**, a liquid-cooled, turbocharged, inline 4-cylinder compression-ignition aero-diesel engine certified under **EASA TCDS E.200 Issue 12**.

The available real-world datasets originate from four distinct physical domains:
1. **General Aviation Air-Cooled Avgas Operations** (`ngafid_fleet`)
2. **Automotive Turbocharged Spark-Ignition Dynamometer** (`liu_ice`, `engine_fault_db`)
3. **Marine Heavy-Fuel Low-Speed Diesel Test Bed** (`marine_engine`, `3500_default`)
4. **Autonomous Electric Fixed-Wing UAV Flight** (`alfa_uav`)
5. **Commercial Turbofan Jet Engine Simulation** (`nasa_cmapss`)

```
+-----------------------------------------------------------------------------------------------------------------------+
|                                          PROPULSION DOMAIN COMPARISON MATRIX                                          |
+---------------------+---------------------+----------------------+---------------------+------------------------------+
| Engineering Feature | Target: Austro AE330| NGAFID Fleet (GA)    | LiU-ICE Bench       | Marine Diesel (Matsui)       |
+---------------------+---------------------+----------------------+---------------------+------------------------------+
| Engine Cycle        | 4-Stroke Diesel     | 4-Stroke Otto (Spark)| 4-Stroke Otto (SI)  | 4-Stroke Diesel (CI)         |
| Cylinder Layout     | Inline 4-Cylinder   | Boxer 4 & 6-Cylinder | Inline 4-Cylinder   | Inline 3-Cylinder            |
| Displacement        | 1,991 cm³ (1.99 L)  | 5,900 cm³ (5.9 L)    | ~2,000 cm³ (2.0 L)  | ~30,000 cm³ (30.0 L)         |
| Fuel Type           | JET A-1 / JP-8      | 100LL Avgas          | Gasoline            | Heavy Fuel Oil (Marine)      |
| Fuel Injection      | Common Rail (CRDI)  | Continuous Port / Carb| Port / Direct Inj  | Mechanical In-line Pump      |
| Aspiration          | Turbo + Intercooler | Naturally Aspirated  | Turbo + Intercooler | Turbo + Charge Air Cooler    |
| Cooling System      | Liquid Coolant Loop | Air-Cooled Fins      | Liquid Coolant Loop | Liquid Seawater/Freshwater   |
| Operating Speed     | 3,880 RPM (Crank)   | 2,100 - 2,700 RPM    | 800 - 3,200 RPM     | 400 - 950 RPM                |
| Operating Altitude  | 0 - 25,000 ft       | 0 - 15,000 ft        | Sea Level Stand     | Sea Level Stand              |
+---------------------+---------------------+----------------------+---------------------+------------------------------+
```

---

## 2. Variable Comparability & Transformation Matrix

Variables across datasets cannot be pooled blindly. They fall into three distinct physical compatibility categories:

### 2.1 Category 1: Directly Comparable Variables
These measurements share the same physical phenomenon, governing equations, and operational magnitude across domains:
- **Outside Air Temperature (`OAT` / `ambient_temp`):** Governed by atmospheric thermodynamics; directly comparable in Celsius or Kelvin.
- **Ambient Barometric Pressure (`ambient_press` / `altimeter_setting`):** Direct hydrostatic barometric reference across all datasets.
- **Exhaust Gas Temperature Spread ($\Delta \text{EGT} = \text{EGT}_{\max} - \text{EGT}_{\min}$):** In both spark-ignition (NGAFID) and diesel (Marine), individual cylinder EGT dispersion directly flags fuel delivery imbalance, injector clogging, or misfire.

### 2.2 Category 2: Comparable Only After Justified Transformation
These channels represent equivalent physical phenomena, but operate in different units, coordinate frames, or engine geometries:
1. **Engine Rotational Speed:**
   - LiU-ICE measures $\omega$ in radians per second (`rad/s`).
   - NGAFID and Marine measure $N$ in revolutions per minute (`RPM`).
   - *Transformation:* $N_{\text{RPM}} = \omega \times \frac{60}{2\pi}$.
2. **Manifold Absolute Pressure Ratio:**
   - Absolute manifold pressure depends heavily on ambient barometric pressure and turbocharger design.
   - *Transformation:* Compute the pressure ratio $\Pi = \frac{P_{\text{manifold}}}{P_{\text{ambient}}}$. This nondimensional pressure ratio normalizes sea-level test stands (LiU-ICE) against high-altitude flight regimes (NGAFID).
3. **Throttle Position Demand:**
   - LiU-ICE and EngineFaultDB record explicit throttle position (0–100%).
   - NGAFID lacks an explicit throttle angle sensor.
   - *Transformation:* Invert the propeller power curve using fuel flow and RPM: $\text{Throttle}_{\text{est}} = f(N_{\text{RPM}}, \dot{m}_{\text{fuel}}, \text{Alt})$.

### 2.3 Category 3: Not Directly Comparable (Domain Boundary Barriers)
These channels represent fundamentally incompatible physical systems and must **never** be combined or transferred:
1. **Marine In-Cylinder Pressure vs Austro AE330:**
   - Marine diesel operates at massive thermal inertia, low rotational speed (600 RPM), and heavy bunker fuel, resulting in long ignition delay periods.
   - While the physical equation for peak cylinder pressure ($P_{\max} \propto \text{CR} \cdot P_{\text{boost}}$) holds, the numerical values cannot directly validate high-speed 3,880 RPM aero-diesel combustion.
2. **ALFA Electric Motor Telemetry vs Internal Combustion:**
   - ALFA UAV engine failure consists of abrupt electrical power cutoffs to a brushless DC motor.
   - It possesses zero CHT, EGT, oil pressure, or intake manifold dynamics.
   - *Boundary:* ALFA is strictly isolated to the **aircraft flight dynamics and Return-To-Base (RTB) glide module**, completely separate from engine thermodynamic diagnostics.
3. **NASA C-MAPSS Turbofan Pressures vs Piston Engines:**
   - Continuous Brayton cycle compressor discharge pressure ($P_{30}$) and turbine temperature ($T_{50}$) follow continuous fluid dynamic turbomachinery laws, not reciprocating intermittent combustion.
   - *Boundary:* C-MAPSS is restricted to **RUL prognostic algorithm benchmarking**, never mixed with piston engine feature tables.

---

## 3. Strict Non-Pooling Policy & Modularity Rule

In accordance with Section 7 of the Phase 2 instructions:
> **CRITICAL RULE:** Different engine datasets shall NOT be merged into a single indiscriminate model-training table.

### Architectural Enforcement:
- Models trained on `liu_ice` will act as **Intake Subsystem Anomaly Specialists** (calibrated on turbo boost and manifold air leaks).
- Models trained on `engine_fault_db` will act as **Combustion & Lambda Specialists** (calibrated on spark misfire and air-fuel imbalance).
- Models trained on `marine_engine` will act as **Compression-Ignition Specialists** (calibrated on injector nozzle clogging and heat exchanger fouling).
- Models trained on `ngafid_fleet` will act as **Aero-Piston Fleet Baseline Estimators** (calibrated on multi-flight general aviation thermal dispersion).
- Models trained on `alfa_uav` will act as **UAV Glide Contingency Evaluators** (calibrated on emergency descent reachability).

Each module preserves its physical evidentiary provenance, preventing cross-domain methodological corruption.
