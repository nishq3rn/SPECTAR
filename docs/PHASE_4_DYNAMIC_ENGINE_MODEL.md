# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 4 Deliverable 5: Dynamic Engine State Model, Numerical Integration & Governor Control
**Document ID:** `SPEC-DOC-046`  
**Classification:** Proprietary / Aerospace Dynamics & Control Engineering  
**Reference Engine:** Austro Engine AE330 (E4P-C)  
**Status:** Approved / Model Implemented

---

### 1. Dynamic System State Vector Definition

The continuous-time dynamic behavior of the Austro Engine AE330 power plant is formulated as an initial-value system of coupled nonlinear Ordinary Differential Equations (ODEs). The continuous state vector $\mathbf{x}(t) \in \mathbb{R}^4$ comprises the primary mechanical and thermal energy storage states of the engine:

$$\mathbf{x}(t) = \begin{bmatrix} \omega(t) \\ T_{\text{cht}}(t) \\ T_{\text{cool}}(t) \\ T_{\text{oil}}(t) \end{bmatrix} = \begin{bmatrix} \text{Crankshaft angular velocity } [\text{rad/s}] \\ \text{Cylinder head metal temperature } [\text{K}] \\ \text{Engine liquid coolant temperature } [\text{K}] \\ \text{Engine lubrication oil temperature } [\text{K}] \end{bmatrix}$$

The input vector $\mathbf{u}(t)$ defines external flight conditions and pilot/autopilot control commands:
$$\mathbf{u}(t) = \begin{bmatrix} u_{\text{th}}(t) \\ h(t) \\ V_{\text{tas}}(t) \\ \Delta T_{\text{ISA}}(t) \end{bmatrix} = \begin{bmatrix} \text{Power Lever Demand } [0.0 \dots 1.0] \\ \text{Geometric flight altitude } [\text{m}] \\ \text{True airspeed } [\text{m/s}] \\ \text{Atmospheric ISA temperature offset } [\text{K}] \end{bmatrix}$$

The continuous-time state evolution is governed by:
$$\dot{\mathbf{x}}(t) = \mathbf{f}\left( \mathbf{x}(t), \mathbf{u}(t), \mathbf{\theta}_{\text{phys}}(t) \right)$$
where $\mathbf{\theta}_{\text{phys}}(t)$ represents time-varying physical health and fault progression scaling factors.

---

### 2. Rotational Dynamics & FADEC Governor Model

#### 2.1 Rigid-Body Crankshaft Acceleration
The rotational inertia of the power plant comprises the crankshaft, counterweights, connecting rods, pistons, dual-mass flywheel, gearbox, and propeller:
$$J_{\text{total}} = J_{\text{crank}} + \frac{J_{\text{prop}}}{i_{\text{gear}}^2}$$
where $J_{\text{crank}} = 0.18\,\text{kg}\cdot\text{m}^2$, $J_{\text{prop}} = 0.85\,\text{kg}\cdot\text{m}^2$, and gearbox reduction ratio $i_{\text{gear}} = 1.69$.
Effective inertia reflected to the crankshaft:
$$J_{\text{eff}} = 0.18 + \frac{0.85}{1.69^2} = 0.18 + 0.2976 = 0.4776\,\text{kg}\cdot\text{m}^2$$

By Newton's second rotational law:
$$J_{\text{eff}} \frac{d\omega}{dt} = T_{\text{brake}}(t) - T_{\text{load}}(t)$$

#### 2.2 Constant-Speed Propeller Governor Regulation
In modern general aviation aero-diesels (including the Austro AE330 and Diamond DA42-VI / MALE UAVs), a single-lever power control system operates in conjunction with an electro-hydraulic constant-speed governor:
- Below $1,800\,\text{RPM}$, the propeller blades are held against the fine-pitch mechanical stop ($12.0^\circ$).
- Above $1,800\,\text{RPM}$, the governor modulates blade pitch angle $\beta$ dynamically to match propeller power absorption to engine brake power, maintaining crankshaft speed at the commanded governor set-point.

The FADEC schedules target engine speed as a function of power demand:
$$\omega_{\text{target}}(u_{\text{th}}) = \omega_{\text{idle}} + \left( \omega_{\text{rated}} - \omega_{\text{idle}} \right) \cdot \sqrt{u_{\text{th}}}$$
where:
- $\omega_{\text{idle}} = 890.0 \times \frac{2\pi}{60} = 93.20\,\text{rad/s}$
- $\omega_{\text{rated}} = 3880.0 \times \frac{2\pi}{60} = 406.31\,\text{rad/s}$

The governor closed-loop response exhibits first-order tracking dynamics with hydraulic governor time constant $\tau_{\text{gov}} = 0.80\,\text{s}$:
$$\frac{d\omega}{dt} = \frac{\omega_{\text{target}}(u_{\text{th}}) - \omega(t)}{\tau_{\text{gov}}}$$

This model captures both instantaneous torque loading transient response and governor speed settling behavior during rapid throttle step changes.

---

### 3. Thermal State Differential Equations

The three thermal states exhibit significantly slower time constants than rotational acceleration:
- Mechanical inertia time constant: $\tau_{\text{mech}} \approx 0.5 - 1.2\,\text{s}$
- CHT metal thermal inertia time constant: $\tau_{\text{cht}} \approx 30 - 60\,\text{s}$
- Coolant jacket thermal inertia time constant: $\tau_{\text{cool}} \approx 90 - 180\,\text{s}$
- Lubrication oil thermal inertia time constant: $\tau_{\text{oil}} \approx 120 - 240\,\text{s}$

#### 3.1 State Equation for Cylinder Head Metal Temperature ($T_{\text{cht}}$)
$$\frac{dT_{\text{cht}}}{dt} = \frac{1}{C_{\text{head}}} \left[ k_{\text{comb}} \cdot \left( \frac{P_{\text{brake}}}{P_{\text{rated}}} \right) \cdot \left( T_{\text{egt}} - T_{\text{cht}} \right) - k_{\text{hc}} \cdot (1 - f_{\text{leak}}) \cdot \left( T_{\text{cht}} - T_{\text{cool}} \right) \right]$$
where thermal capacitance $C_{\text{head}} = M_{\text{head}} \cdot c_{p,\text{head}} = 18.0\,\text{kg} \times 900.0\,\text{J/(kg}\cdot\text{K)} = 16,200\,\text{J/K}$.

#### 3.2 State Equation for Coolant System Temperature ($T_{\text{cool}}$)
$$\frac{dT_{\text{cool}}}{dt} = \frac{1}{C_{\text{cool}}} \left[ k_{\text{hc}} (1 - f_{\text{leak}}) (T_{\text{cht}} - T_{\text{cool}}) + k_{\text{oc}} (T_{\text{oil}} - T_{\text{cool}}) - \dot{Q}_{\text{radiator}} \right]$$
where:
$$C_{\text{cool}} = M_{\text{cool}} \cdot c_{p,\text{cool}} \cdot (1 - f_{\text{leak}}) = 7.5\,\text{kg} \times 3800.0\,\text{J/(kg}\cdot\text{K)} \times (1 - f_{\text{leak}})$$
$$\dot{Q}_{\text{radiator}} = \alpha_{\text{thermo}}(T_{\text{cool}}) \cdot \epsilon_{\text{rad}} \cdot (1 - f_{\text{foul}}) \cdot \dot{m}_{\text{ram}} \cdot c_{p,\text{air}} \cdot \left( T_{\text{cool}} - T_{\text{amb}} \right)$$

Thermostat opening characteristic $\alpha_{\text{thermo}}$:
$$\alpha_{\text{thermo}}(T_{\text{cool}}) = \text{clip}\left( \frac{T_{\text{cool}} - 348.15\,\text{K}}{10.0\,\text{K}}, 0.05, 1.0 \right)$$

#### 3.3 State Equation for Lubrication Oil Temperature ($T_{\text{oil}}$)
$$\frac{dT_{\text{oil}}}{dt} = \frac{1}{C_{\text{oil}}} \left[ k_{\text{fric}} \cdot P_{\text{fric}} - k_{\text{oc}} (T_{\text{oil}} - T_{\text{cool}}) \right]$$
where:
- $C_{\text{oil}} = M_{\text{oil}} \cdot c_{p,\text{oil}} = 6.0\,\text{kg} \times 2000.0\,\text{J/(kg}\cdot\text{K)} = 12,000\,\text{J/K}$
- Mechanical friction power dissipation fraction to oil $k_{\text{fric}} = 0.70$
- Oil-cooler heat transfer conductance $k_{\text{oc}} = 220.0\,\text{W/K}$

---

### 4. Numerical Discretization & Stability Analysis

#### 4.1 Integration Scheme (Stabilized Forward Euler with Physical State Bounding)
Given that the fastest mechanical eigenvalue is $\lambda_{\text{mech}} \approx -1 / 0.80 = -1.25\,\text{s}^{-1}$, and the fastest thermal eigenvalue is $\lambda_{\text{cht}} \approx -1 / 30 = -0.033\,\text{s}^{-1}$, the dynamic system is moderately stiff.

For real-time digital twin execution at standard aviation telemetry rates ($\Delta t = 1.0\,\text{s}$), the model implements an explicit Forward Euler predictor with physical invariant clamping:

$$\mathbf{x}_{k+1} = \mathbf{x}_k + \Delta t \cdot \mathbf{f}\left( \mathbf{x}_k, \mathbf{u}_k, \mathbf{\theta}_k \right)$$

#### 4.2 Numerical Stability Verification
For Forward Euler stability of linear sub-dynamics $\dot{y} = -\lambda y$, the step size must satisfy:
$$\Delta t < \frac{2}{|\lambda_{\max}|}$$
With $|\lambda_{\max}| \approx 1.25\,\text{s}^{-1}$ (governor tracking):
$$\Delta t_{\text{critical}} = \frac{2}{1.25} = 1.60\,\text{s}$$
Our chosen integration time step $\Delta t = 1.0\,\text{s} < 1.60\,\text{s}$ ensures asymptotic stability without numerical oscillation.

#### 4.3 Invariant State Clamping
To prevent floating-point runaway under severe, compounding fault conditions (e.g. combined total coolant loss and intake blockage), states are physically bounded according to certified material and operational thresholds:

| State Variable | Minimum Physical Bound | Maximum Physical Bound | Operational Limit Reference |
| :--- | :--- | :--- | :--- |
| **Crankshaft Speed** ($\omega$) | $62.83\,\text{rad/s}$ ($600\,\text{RPM}$) | $471.24\,\text{rad/s}$ ($4500\,\text{RPM}$) | EASA TCDS E.200 (Max overspeed $4200\,\text{RPM}$) |
| **Cylinder Head Temp** ($T_{\text{cht}}$) | $250.0\,\text{K}$ ($-23.15\,^\circ\text{C}$) | $600.0\,\text{K}$ ($326.85\,^\circ\text{C}$) | Aluminum alloy 2618 melting threshold |
| **Coolant Temp** ($T_{\text{cool}}$) | $250.0\,\text{K}$ ($-23.15\,^\circ\text{C}$) | $420.0\,\text{K}$ ($146.85\,^\circ\text{C}$) | Pressurized coolant boiling point at 2.0 bar |
| **Oil Temp** ($T_{\text{oil}}$) | $250.0\,\text{K}$ ($-23.15\,^\circ\text{C}$) | $450.0\,\text{K}$ ($176.85\,^\circ\text{C}$) | Synthetic polyalphaolefin thermal breakdown |

---

### 5. Steady-State Equilibrium Initialization

To eliminate initial startup transients in simulation runs, `EngineDynamicSimulator.set_settled_operating_point()` computes steady-state equilibrium values prior to time stepping:
1. Target governor speed is determined for initial throttle demand $u_{\text{th},0}$.
2. Atmospheric state is evaluated at initial altitude $h_0$ and airspeed $V_0$.
3. Indicated torque, friction, and brake power are evaluated at equilibrium speed.
4. Thermal states are initialized to equilibrium operating temperatures:
   - $T_{\text{cool}} = 353.15\,\text{K}$ ($80.0\,^\circ\text{C}$, regulated by thermostat).
   - $T_{\text{oil}} = 358.15\,\text{K}$ ($85.0\,^\circ\text{C}$, warm equilibrium).
   - $T_{\text{cht}} = T_{\text{cool}} + \frac{\dot{Q}_{\text{comb}\to\text{head}}}{k_{\text{hc}}} \approx 393.15\,\text{K}$ ($120.0\,^\circ\text{C}$).

This initialization guarantees that simulated flights start cleanly at true trimmed cruise, climb, or loiter conditions without artificial warmup artifacts.
