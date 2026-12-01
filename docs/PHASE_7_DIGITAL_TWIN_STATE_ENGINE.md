# PROJECT SPECTAR — SPEC-DOC-092
## Digital Twin State Engine, Numerical Solver, and Sub-Cycling Integration Specification
**Document ID:** SPEC-DOC-092  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Computational Engine Simulation & Architecture Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Core Engine Responsibilities

The Digital Twin State Engine constitutes the primary computational backbone of Project SPECTAR. It bridges discrete asynchronous telemetry packets with continuous-time thermodynamic and rotordynamic physics.

`SPEC-DOC-092` defines the modular architecture, numerical integration routines, sub-cycling time stepping, and state propagation pipeline implemented in:
- [twin_core.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/twin_core.py)
- [state_updater.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/state_updater.py)
- [integration.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/numerical/integration.py)
- [time_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/numerical/time_manager.py)

---

### 2. State Propagation Architecture

```
                  +----------------------------------------------+
                  |               Incoming Telemetry             |
                  |  [timestamp, throttle, RPM, MAP, Temps, etc] |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |         SimulationTimeManager                |
                  |  - Validates delta_t (checks reversals/gaps) |
                  |  - Clamps steps > 0.50s; ignores dt <= 0     |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |              StateUpdater.step()             |
                  |  1. Continuous ODE integration (RK4):        |
                  |     - d(omega)/dt: Rotational acceleration   |
                  |     - d(P_im)/dt:  Manifold filling          |
                  |     - d(T_i)/dt:   Thermal 3-node network    |
                  |  2. Algebraic & derived variable computation:|
                  |     - Torque, Power, BSFC, Airflow, EGT      |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |       PhysicalConstraintChecker              |
                  |  - Mathematical, Plausibility, EASA Limits   |
                  |  - Applies soft/hard safety clamping         |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |          DigitalTwinCore Observer            |
                  |  - Evaluates Expected Behaviour Baseline     |
                  |  - Calculates Residuals & Z-Scores           |
                  |  - Updates Engine Health Index (0 - 100)     |
                  +----------------------------------------------+
```

---

### 3. Continuous State Vector ODE Formulation

The continuous state vector is:

$$\mathbf{x}(t) = \begin{bmatrix} \omega(t) \\ P_{\text{im}}(t) \\ T_{\text{cht}}(t) \\ T_{\text{coolant}}(t) \\ T_{\text{oil}}(t) \end{bmatrix} \in \mathbb{R}^5$$

The coupled differential equation $\frac{d\mathbf{x}}{dt} = \mathbf{f}(\mathbf{x}(t), \mathbf{u}(t), \mathbf{p})$ evaluates:

$$\frac{d\omega}{dt} = \frac{T_{\text{ind}}(\mathbf{x}, \mathbf{u}) - T_{\text{fric}}(\mathbf{x}) - T_{\text{prop}}(\omega)}{J_{\text{eff}}}$$

$$\frac{dP_{\text{im}}}{dt} = \frac{R_{\text{air}} T_{\text{im}}}{V_{\text{im}}} \left(\dot{m}_{\text{comp}}(\mathbf{u}, \omega, P_{\text{im}}) - \dot{m}_{\text{cyl}}(\omega, P_{\text{im}})\right)$$

$$\frac{dT_{\text{cht}}}{dt} = \frac{0.18 \cdot \dot{Q}_{\text{fuel}} - G_{\text{hc}}(T_{\text{cht}} - T_{\text{coolant}})}{C_{\text{head}}}$$

$$\frac{dT_{\text{coolant}}}{dt} = \frac{G_{\text{hc}}(T_{\text{cht}} - T_{\text{coolant}}) + G_{\text{oc}}(T_{\text{oil}} - T_{\text{coolant}}) - \dot{Q}_{\text{rad}}}{C_{\text{cool}}}$$

$$\frac{dT_{\text{oil}}}{dt} = \frac{0.75 \cdot P_{\text{fric}} + 0.04 \cdot \dot{Q}_{\text{fuel}} - G_{\text{oc}}(T_{\text{oil}} - T_{\text{coolant}})}{C_{\text{oil}}}$$

---

### 4. 4th-Order Runge-Kutta (RK4) with Adaptive Sub-Cycling

For numerical stability across stiffness transitions (e.g. rapid throttle snaps where manifold filling time constant $\tau_{\text{im}} \approx 0.05\,\text{s}$ interacts with thermal time constants $\tau_{\text{therm}} \approx 120\,\text{s}$), the integrator subdivides telemetry intervals $\Delta t$ into sub-steps:

$$h = \min\left(\Delta t, 0.020\,\text{s}\right)$$

$$N_{\text{sub}} = \left\lceil \frac{\Delta t}{h} \right\rceil, \quad h_{\text{eff}} = \frac{\Delta t}{N_{\text{sub}}}$$

Within each sub-step:
$$k_1 = \mathbf{f}(\mathbf{x}_n, \mathbf{u})$$
$$k_2 = \mathbf{f}\left(\mathbf{x}_n + \frac{h}{2} k_1, \mathbf{u}\right)$$
$$k_3 = \mathbf{f}\left(\mathbf{x}_n + \frac{h}{2} k_2, \mathbf{u}\right)$$
$$k_4 = \mathbf{f}\left(\mathbf{x}_n + h k_3, \mathbf{u}\right)$$
$$\mathbf{x}_{n+1} = \mathbf{x}_n + \frac{h}{6} (k_1 + 2k_2 + 2k_3 + k_4)$$

Local truncation error is $\mathcal{O}(h^5)$, providing sub-millibar pressure precision and sub-RPM speed tracking without numerical divergence.
