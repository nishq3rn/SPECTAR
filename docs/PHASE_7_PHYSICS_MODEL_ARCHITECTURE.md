# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Physics-Based Aero-Piston Model Architecture & Multi-Fidelity Tiering
**Document ID:** `SPEC-DOC-084`  
**Classification:** Core Mathematical Architecture Blueprint  
**Phase:** Phase 7: Physics-Based Aero-Piston Engine Modelling and Digital Twin Core  
**Date:** November 17, 2026  
**Status:** APPROVED / IMPLEMENTED  

---

### 1. Multi-Fidelity Modelling Tiering

To balance physical realism with the sub-millisecond execution constraints of UAV telemetry processors, Project SPECTAR defines three distinct tiers of physical fidelity:

```
+----------------------------------------------------------------------------------------------------+
|                                    PHYSICS MODEL FIDELITY TIERS                                    |
+--------------------+------------------------------------+------------------------------------------+
| Fidelity Level     | Mathematical Representation        | Operational Role in SPECTAR              |
+--------------------+------------------------------------+------------------------------------------+
| Level 1:           | Algebraic steady-state maps        | Fast baseline expected values under      |
| Quasi-Steady State | y_ss = f(N, throttle, alt)         | stabilized cruise flight conditions      |
+--------------------+------------------------------------+------------------------------------------+
| Level 2:           | Mean Value Engine Model (MVEM)     | Primary physics core: simulates dynamic  |
| Dynamic State      | dx/dt = f(x, u, theta, t)          | transient manifold filling, inertia,     |
| Model              | Differential-algebraic equations   | and multi-node thermal capacitance       |
+--------------------+------------------------------------+------------------------------------------+
| Level 3:           | Telemetry-corrected observer twin  | Online digital twin tracking live        |
| Telemetry-Corrected| dx_hat/dt = f(x_hat, u) + K*(y - y_hat)| telemetry, generating innovation residuals|
| Observer Twin      | Luenberger / EKF observer          | for AI fault diagnosis and prognostics   |
+--------------------+------------------------------------+------------------------------------------+
```

Phase 7 implements **Level 2 (Dynamic Mean Value Engine Model)** with full architectural interfaces for **Level 3 (Telemetry-Corrected Observer)**.

---

### 2. Modular Submodel Decomposition

The physical engine core is partitioned into nine decoupled, strongly-typed subsystems:

```
                                      +--------------------------+
                                      |   ATMOSPHERIC MODEL      |
                                      |   P_amb, T_amb, rho_amb  |
                                      +--------------------------+
                                                   |
                                                   v
+--------------------------+          +--------------------------+          +--------------------------+
|      FUEL SYSTEM         |          |    AIR & INTAKE SYSTEM   |          |     FADEC THROTTLE       |
|  m_dot_fuel, Q_dot_fuel  | -------> |  P_im, m_dot_air, boost  | <------- |  Command alpha (0-100%)  |
+--------------------------+          +--------------------------+          +--------------------------+
            |                                      |                                      |
            +-------------------+                  |                                      |
                                v                  v                                      |
                      +---------------------------------------+                           |
                      |   COMBUSTION & THERMODYNAMICS         |                           |
                      |   IMEP, Indicated Torque, Heat Release|                           |
                      +---------------------------------------+                           |
                                           |                                              |
                                           v                                              |
                      +---------------------------------------+                           |
                      |   MECHANICAL LOSSES & FRICTION        |                           |
                      |   FMEP, PMEP, T_fric                  |                           |
                      +---------------------------------------+                           |
                                           |                                              |
                                           v                                              |
                      +---------------------------------------+     Propeller Load Demand |
                      |   ROTATIONAL SHAFT DYNAMICS           | <-------------------------+
                      |   J domega/dt = T_ind - T_fric - T_load|
                      +---------------------------------------+
                                           |
                                           +-------------------+
                                           v                   v
                      +--------------------------+    +--------------------------+
                      |   THERMAL NETWORK        |    |   RESIDUAL ENGINE        |
                      |   T_cht, T_coolant, T_oil|    |   r(t) = y_obs - y_pred  |
                      +--------------------------+    +--------------------------+
```

---

### 3. Subsystem Mathematical Coupling

#### A. Air Path & Manifold Filling Dynamics
The air intake manifold downstream of the compressor and intercooler acts as a finite pneumatic capacitance ($V_{\text{im}} = 0.0035\,\text{m}^3$). Mass conservation governs manifold pressure evolution:
$$\frac{dP_{\text{im}}}{dt} = \frac{R_{\text{air}} T_{\text{im}}}{V_{\text{im}}} \left( \dot{m}_{\text{comp}}(N, \alpha, P_{\text{amb}}) - \dot{m}_{\text{cyl}}(N, P_{\text{im}}, T_{\text{im}}) \right)$$

Cylinder air intake is governed by the speed-density equation:
$$\dot{m}_{\text{cyl}} = \eta_{\text{vol}}(N, P_{\text{im}}) \cdot \frac{P_{\text{im}}}{R_{\text{air}} T_{\text{im}}} \cdot \frac{V_d N}{120}$$

#### B. Rotational Speed Dynamics
Crankshaft acceleration satisfies Newton's second law for rotating assemblies:
$$J_{\text{eff}} \frac{d\omega}{dt} = T_{\text{ind}} - T_{\text{fric}} - T_{\text{load}}$$
$$\omega = \frac{2\pi N}{60}$$
where $J_{\text{eff}} = J_{\text{eng}} + \frac{J_{\text{prop}}}{i^2} = 0.185 + \frac{1.250}{1.690^2} = 0.6227\,\text{kg}\cdot\text{m}^2$.

#### C. Friction & Mechanical Losses
Friction Mean Effective Pressure (FMEP) is calculated via the Millington & Hartles correlation:
$$\text{FMEP} = C_0 + C_1 P_{\text{max}} + C_2 \bar{S}_p + C_3 \bar{S}_p^2$$
where $\bar{S}_p = \frac{2 S N}{60}$ is mean piston speed ($S = 0.092\,\text{m}$).

#### D. Multi-Node Lumped Thermal Capacitance Network
Three coupled differential equations model heat distribution across the metal structure, coolant, and lubricant:
$$C_{\text{head}} \frac{dT_{\text{cht}}}{dt} = \dot{Q}_{\text{comb}} - h_{\text{head-coolant}} A_{\text{hc}} (T_{\text{cht}} - T_{\text{coolant}})$$
$$C_{\text{coolant}} \frac{dT_{\text{coolant}}}{dt} = h_{\text{head-coolant}} A_{\text{hc}} (T_{\text{cht}} - T_{\text{coolant}}) + \dot{Q}_{\text{oil-cooler}} - \dot{Q}_{\text{radiator}}(v_{\text{air}}, T_{\text{amb}})$$
$$C_{\text{oil}} \frac{dT_{\text{oil}}}{dt} = \dot{Q}_{\text{fric}} - \dot{Q}_{\text{oil-cooler}}(T_{\text{oil}} - T_{\text{coolant}})$$

---

### 4. Computational Efficiency & Real-Time Guarantees

- **Integration Frequency:** 20.0 Hz internal physics clock ($\Delta t = 0.05\,\text{s}$).
- **Solver Options:** 4th-Order Runge-Kutta (RK4) for maximum numerical fidelity and semi-implicit Euler for ultra-low-latency deployment.
- **Latency Budget:** Benchmarked at $< 0.15\,\text{ms}$ per update step on standard CPU, comfortably executing within the $100\,\text{ms}$ ($10\,\text{Hz}$) avionics telemetry interval.
