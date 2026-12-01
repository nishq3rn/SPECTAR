# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Digital Twin Scope, Capability Matrix & Operational Boundary
**Document ID:** `SPEC-DOC-081`  
**Classification:** Digital Twin Core Architecture Specification  
**Phase:** Phase 7: Physics-Based Aero-Piston Engine Modelling and Digital Twin Core  
**Date:** November 17, 2026  
**Status:** APPROVED / IMPLEMENTED  

---

### 1. Purpose and Engineering Role of the Digital Twin

The SPECTAR Digital Twin is a real-time, physics-informed computational observer representing the thermo-mechanical propulsion system of a Medium Altitude Long Endurance (MALE) Unmanned Aerial Vehicle (UAV).

Rather than functioning as a cosmetic 3D dashboard or an unconstrained black-box neural emulator, the digital twin serves as a **formal physics reference standard**. It continuously computes the expected thermodynamic and rotational state of an aero-piston engine under live flight conditions (ambient pressure, temperature, throttle position, and flight speed), comparing model-projected states against live telemetry observations to generate diagnostic innovations and residuals.

```
+---------------------------------------------------------------------------------------------------+
|                                  SPECTAR DIGITAL TWIN CORE                                         |
+---------------------------------------------------------------------------------------------------+
|  FLIGHT TELEMETRY INPUTS                                     CERTIFIED ENGINE PARAMETERS          |
|  - Throttle Command (%)                                      - Austro AE330 MVEM Parameters       |
|  - Ambient Air Data (P_amb, T_amb, h)                        - Geometric Specs (Bore/Stroke/V_d)  |
|  - Live Sensors (RPM, MAP, Oil P/T, CHT, EGT)                - Certified Limits (EASA TCDS E.200) |
+---------------------------------------------------------------------------------------------------+
                                           |                                     |
                                           v                                     v
+---------------------------------------------------------------------------------------------------+
|  PHYSICS OBSERVER ENGINE (20.0 Hz Integration Sub-Cycling)                                        |
|  - ISA 1976 Ambient Atmosphere Reduction                                                          |
|  - Turbocharger Boost & Manifold Filling Dynamics (dp_im/dt)                                      |
|  - Crankshaft Rotational Dynamics (J domega/dt = T_ind - T_fric - T_prop)                         |
|  - Multi-Node Thermal Network (dT_cht/dt, dT_coolant/dt, dT_oil/dt)                               |
|  - Millington-Hartles / Chen-Flynn Mechanical Friction (FMEP)                                      |
+---------------------------------------------------------------------------------------------------+
                                           |
                                           v
+---------------------------------------------------------------------------------------------------+
|  RESIDUAL ARBITRATION & STATE ESTIMATION GATEWAY                                                  |
|  - Innovation Vector: r(t) = y_observed(t) - y_predicted(t)                                       |
|  - Physical Validity & Boundary Verification ([0, 4500 RPM], non-negative pressure)               |
|  - State Confidence & Model Uncertainty Classification                                            |
|  - Handoff to AI Diagnostic Classifier & Mission Reliability Engine                               |
+---------------------------------------------------------------------------------------------------+
```

---

### 2. Operational Variable Classification Matrix

To preserve scientific rigor, the digital twin enforces strict categorisation of all variables, preventing estimated or synthetic states from ever being falsely presented as certified physical transducer measurements.

Every variable in SPECTAR belongs to one of four strict categories:

1. **Category 1: Directly Measured Variables (`DIRECTLY_MEASURED`)**  
   Primary physical quantities acquired by aircraft avionics or engine FADEC transducers at discrete sampling intervals.
2. **Category 2: Model-Estimated Variables (`MODEL_ESTIMATED`)**  
   Unmeasured internal engine states reconstructed through differential equations, thermodynamic balances, or calibrated physical correlations.
3. **Category 3: Derived Engineering Variables (`DERIVED_ENGINEERING`)**  
   Deterministic physical calculations derived directly from measured or estimated variables via closed-form algebraic definitions (e.g., angular velocity from RPM, power from torque and speed).
4. **Category 4: Unavailable Variables (`UNAVAILABLE`)**  
   Quantities required for full laboratory CFD or crank-angle combustion simulations that are physically unobtainable on production MALE UAV airframes during operational flight.

---

### 3. Comprehensive Variable Capability Register

The complete variable registry is formally cataloged in machine-readable format at [`data/manifests/digital_twin_variable_registry.csv`](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/digital_twin_variable_registry.csv). The table below details the primary operational variables:

| Variable Identifier | Symbol | Physical Meaning | Engineering Unit | Category | Model Dependency | Physical Relationship | Expected Flight Range |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :---: |
| `engine_speed_rpm` | $N$ | Crankshaft rotational speed | $\text{RPM}$ | `DIRECTLY_MEASURED` | None (Sensor) | Hall effect crankshaft tooth pulse rate | $0.0 \dots 4500.0$ |
| `engine_angular_velocity` | $\omega$ | Crankshaft angular speed | $\text{rad/s}$ | `DERIVED_ENGINEERING` | `engine_speed_rpm` | $\omega = \frac{2\pi N}{60}$ | $0.0 \dots 471.2$ |
| `manifold_pressure_bar` | $P_{\text{im}}$ | Intake manifold absolute pressure | $\text{bar}$ | `DIRECTLY_MEASURED` | None (Sensor) | Piezoresistive bridge downstream of intercooler | $0.20 \dots 3.50$ |
| `oil_pressure_bar` | $P_{\text{oil}}$ | Main gallery oil delivery pressure | $\text{bar}$ | `DIRECTLY_MEASURED` | None (Sensor) | Piezoresistive gallery pressure transducer | $0.20 \dots 9.00$ |
| `oil_temperature_c` | $T_{\text{oil}}$ | Bulk sump oil temperature | $^\circ\text{C}$ | `DIRECTLY_MEASURED` | None (Sensor) | NTC thermistor in oil sump return | $-30.0 \dots 150.0$ |
| `coolant_temperature_c`| $T_{\text{cool}}$ | Cylinder jacket coolant temperature | $^\circ\text{C}$ | `DIRECTLY_MEASURED` | None (Sensor) | NTC thermistor in cylinder jacket | $-30.0 \dots 130.0$ |
| `cylinder_head_temp_c` | $T_{\text{cht}}$ | Cylinder head structural temp | $^\circ\text{C}$ | `DIRECTLY_MEASURED` | None (Sensor) | Type-K thermocouple under spark/injector boss | $-20.0 \dots 260.0$ |
| `exhaust_gas_temp_c` | $T_{\text{egt}}$ | Turbine inlet exhaust temperature | $^\circ\text{C}$ | `DIRECTLY_MEASURED` | None (Sensor) | Type-K thermocouple in exhaust manifold runner | $50.0 \dots 950.0$ |
| `fuel_flow_lph` | $\dot{V}_f$ | Volumetric fuel consumption | $\text{L/h}$ | `DIRECTLY_MEASURED` | None (Sensor) | FADEC common-rail injector pulse integration | $0.0 \dots 65.0$ |
| `fuel_mass_flow_kg_s` | $\dot{m}_f$ | Fuel mass consumption rate | $\text{kg/s}$ | `DERIVED_ENGINEERING` | `fuel_flow_lph` | $\dot{m}_f = \frac{\dot{V}_f}{3600 \times 1000} \cdot \rho_{\text{fuel}}(T)$ | $0.0 \dots 0.0152$ |
| `air_mass_flow_kg_s` | $\dot{m}_a$ | Induction air mass flow rate | $\text{kg/s}$ | `MODEL_ESTIMATED` | $P_{\text{im}}, T_{\text{im}}, N$ | $\dot{m}_a = \eta_v \frac{P_{\text{im}}}{R T_{\text{im}}} \frac{V_d N}{120}$ | $0.0 \dots 0.30$ |
| `indicated_torque_nm` | $T_{\text{ind}}$ | Gross combustion torque | $\text{N}\cdot\text{m}$ | `MODEL_ESTIMATED` | $\dot{m}_f, N, P_{\text{im}}$ | $T_{\text{ind}} = \frac{V_d \cdot \text{IMEP}}{4\pi}$ | $0.0 \dots 520.0$ |
| `friction_torque_nm` | $T_{\text{fric}}$| Mechanical & pumping loss torque | $\text{N}\cdot\text{m}$ | `MODEL_ESTIMATED` | $N, P_{\text{max}}$ | $T_{\text{fric}} = \frac{V_d \cdot \text{FMEP}}{4\pi}$ | $10.0 \dots 95.0$ |
| `brake_torque_nm` | $T_{\text{brake}}$| Net deliverable shaft torque | $\text{N}\cdot\text{m}$ | `MODEL_ESTIMATED` | $T_{\text{ind}}, T_{\text{fric}}$ | $T_{\text{brake}} = T_{\text{ind}} - T_{\text{fric}}$ | $0.0 \dots 450.0$ |
| `brake_power_kw` | $P_{\text{brake}}$| Net engine mechanical power | $\text{kW}$ | `DERIVED_ENGINEERING` | $T_{\text{brake}}, \omega$ | $P_{\text{brake}} = \frac{T_{\text{brake}} \omega}{1000}$ | $0.0 \dots 145.0$ |
| `brake_thermal_eff` | $\eta_{\text{th}}$ | Brake thermal efficiency | $-$ | `DERIVED_ENGINEERING` | $P_{\text{brake}}, \dot{m}_f$ | $\eta_{\text{th}} = \frac{P_{\text{brake}} \times 1000}{\dot{m}_f \cdot \text{LHV}}$ | $0.0 \dots 0.46$ |
| `bsfc_g_kwh` | $\text{BSFC}$ | Brake specific fuel consumption | $\text{g/(kW}\cdot\text{h)}$| `DERIVED_ENGINEERING` | $P_{\text{brake}}, \dot{m}_f$ | $\text{BSFC} = \frac{\dot{m}_f \times 3.6 \times 10^6}{P_{\text{brake}}}$ | $205.0 \dots 500.0$ |
| `in_cylinder_pressure` | $P(\theta)$ | Crank-angle resolved chamber press | $\text{bar}$ | `UNAVAILABLE` | None (Lab only) | Crank-synchronous piezoelectric transducer | N/A (Flight) |
| `direct_turbine_inlet` | $T_{\text{tit}}$ | Direct pre-turbine gas temp | $^\circ\text{C}$ | `UNAVAILABLE` | None (Sensor) | Uncooled ceramic sheath thermocouple | N/A (Flight) |

---

### 4. Digital Twin Operational Boundary & Non-Goals

1. **Real-Time Telemetry Decoupling:** The digital twin is designed as a standalone scientific computing engine. Its internal differential equations advance strictly along a simulated time vector or external telemetry timestamps. It contains zero dependencies on web servers, WebSockets, or UI animation loops.
2. **Boundary on Detailed CFD/Combustion Chemistry:** Spatial finite-element flame-front tracking and detailed chemical kinetics (e.g., GRI-Mech) are out of scope. The twin employs a Mean Value Engine Model (MVEM) representation with lumped-parameter thermal capacitances, achieving microsecond-scale execution speeds suitable for real-time UAV avionics.
3. **No Fabricated Flight Test Claims:** Variables classified as `UNAVAILABLE` will never be synthesized or displayed under the guise of flight telemetry. Model limitations are formally published in model metadata records.
