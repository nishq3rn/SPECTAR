# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Engine State Vector, Input Schema & State Representation
**Document ID:** `SPEC-DOC-085`  
**Classification:** State Space Mathematical Formulation  
**Phase:** Phase 7: Physics-Based Aero-Piston Engine Modelling and Digital Twin Core  
**Date:** November 17, 2026  
**Status:** APPROVED / IMPLEMENTED  

---

### 1. State Space Formulation

The SPECTAR aero-piston digital twin is formulated as a non-linear continuous-time dynamic state-space system with discrete-time telemetry updates:

$$\mathbf{\dot{x}}(t) = \mathbf{f}\left(\mathbf{x}(t), \mathbf{u}(t), \mathbf{w}(t); \boldsymbol{\theta}\right)$$
$$\mathbf{y}(t) = \mathbf{h}\left(\mathbf{x}(t), \mathbf{u}(t), \mathbf{w}(t); \boldsymbol{\theta}\right)$$

Where:
- $\mathbf{x}(t) \in \mathbb{R}^6$ is the internal dynamic state vector.
- $\mathbf{u}(t) \in \mathbb{R}^3$ is the pilot/FADEC control input vector.
- $\mathbf{w}(t) \in \mathbb{R}^3$ is the operating environment disturbance vector.
- $\mathbf{y}(t) \in \mathbb{R}^{10}$ is the measurable telemetry observation vector.
- $\boldsymbol{\theta}$ is the certified parameter vector from `configs/reference_engine.yaml`.

---

### 2. Internal State Vector ($\mathbf{x}$)

The internal state vector represents the dynamic storage elements (momentum, fluid mass, thermal energy) that govern the time evolution of the engine:

```
+--------------------------------------------------------------------------------------------------------+
|                                    INTERNAL STATE VECTOR x(t)                                          |
+-------+--------------------------+-----------------+-------------------+-------------------------------+
| Index | State Variable           | Symbol          | Unit              | Physical Phenomenon           |
+-------+--------------------------+-----------------+-------------------+-------------------------------+
| x_0   | Crankshaft Angular Speed | omega           | rad/s             | Rotating assembly inertia     |
| x_1   | Manifold Absolute Press  | P_im            | Pa (or bar)       | Intake manifold air mass      |
| x_2   | Cylinder Head Temp       | T_cht           | K (or deg C)      | Combustion chamber thermal cap|
| x_3   | Engine Coolant Temp      | T_coolant       | K (or deg C)      | Block coolant jacket thermal  |
| x_4   | Sump Oil Temperature     | T_oil           | K (or deg C)      | Lubrication fluid thermal cap |
| x_5   | Turbocharger Spool State | N_turbo_rel     | ratio [0.0 - 1.0] | Compressor rotor inertia      |
+-------+--------------------------+-----------------+-------------------+-------------------------------+
```

---

### 3. Input & Disturbance Vectors ($\mathbf{u}$ and $\mathbf{w}$)

#### Control Inputs ($\mathbf{u}$):
1. **$u_0 = \alpha$:** FADEC throttle / power lever angle command ($0.0 \dots 100.0\%$).
2. **$u_1 = \beta$:** Propeller governor pitch command or target propeller speed ($\text{RPM}$).
3. **$u_2 = \delta_{\text{fuel}}$:** Fuel trim bias / mixture correction ($0.8 \dots 1.2$, nominal $1.0$).

#### Environmental Disturbances ($\mathbf{w}$):
1. **$w_0 = P_{\text{amb}}$:** Static atmospheric pressure ($\text{Pa}$ or $\text{bar}$).
2. **$w_1 = T_{\text{amb}}$:** Outside static air temperature ($\text{K}$ or $^\circ\text{C}$).
3. **$w_2 = v_{\text{ias}}$:** Indicated airspeed ($\text{m/s}$ or $\text{knots}$), driving ram air cooling flow through nacelle radiators.

---

### 4. Strongly-Typed Data Classes

Implemented in `physics/engine/engine_state.py`:

```python
@dataclass
class EngineState:
    timestamp_s: float
    engine_speed_rpm: float
    engine_angular_velocity_rad_s: float
    manifold_pressure_bar: float
    cylinder_head_temperature_c: float
    coolant_temperature_c: float
    oil_temperature_c: float
    oil_pressure_bar: float
    turbo_spool_ratio: float
    brake_torque_nm: float
    brake_power_kw: float
    fuel_flow_lph: float
    air_mass_flow_kg_s: float
    bsfc_g_kwh: float
    thermal_efficiency: float
    is_valid: bool = True
    validity_status: str = "VALID_NOMINAL"
    uncertainty_score: float = 0.05
```

---

### 5. Initialization & Default Initial Conditions

When the digital twin boots or resets, default initial conditions reflect an initialized engine at standard ground idle:
- $N(0) = 890.0\,\text{RPM}$ ($\omega(0) = 93.20\,\text{rad/s}$).
- $P_{\text{im}}(0) = 1.013\,\text{bar}$ ($101,325\,\text{Pa}$).
- $T_{\text{cht}}(0) = 80.0\,^\circ\text{C}$.
- $T_{\text{coolant}}(0) = 75.0\,^\circ\text{C}$.
- $T_{\text{oil}}(0) = 70.0\,^\circ\text{C}$.
- $P_{\text{oil}}(0) = 3.20\,\text{bar}$.
- $N_{\text{turbo\_rel}}(0) = 0.15$.

Cold start initial conditions ($T = T_{\text{amb}}$) and pre-flight run-up warm initial conditions are configurable via `EngineState.create_cold_start(...)` and `EngineState.create_ground_idle(...)`.
