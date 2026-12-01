# PROJECT SPECTAR — SPEC-DOC-087
## Airflow, Turbocharging, and Manifold Filling Dynamics Specification
**Document ID:** SPEC-DOC-087  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Propulsion Engineering Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Intake Aerodynamics Scope

The Austro Engine AE330 relies on a variable-geometry turbocharger (VGT) and air-to-air intercooler to deliver certified sea-level takeoff power (132 kW) up to its critical altitude of approximately 14,000 ft (4,267 m). In MALE UAV flight operations, intake manifold pressure (MAP) dynamics dictate transient torque response, compressor surge margins, and smoke limits during rapid throttle climbs.

`SPEC-DOC-087` documents the manifold filling differential equation and cylinder breathing formulations implemented in [pressure_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/intake/pressure_model.py), [airflow_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/intake/airflow_model.py), and [intake_conditions.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/intake/intake_conditions.py).

---

### 2. Manifold Filling Dynamic Differential Equation

The intake plenum is treated as a finite control volume $V_{\text{im}} = 0.0035\,\text{m}^3$ (3.5 liters). Applying mass conservation and the ideal gas equation under isothermal assumption across an integration step yields the pressure derivative:

$$\frac{dP_{\text{im}}}{dt} = \frac{R_{\text{air}} \cdot T_{\text{im}}}{V_{\text{im}}} \left(\dot{m}_{\text{comp}} - \dot{m}_{\text{cyl}}\right)$$

where:
- $R_{\text{air}} = 287.05\,\text{J/(kg}\cdot\text{K)}$
- $T_{\text{im}}$ is the absolute temperature of the charge air leaving the intercooler ($\text{K}$)
- $\dot{m}_{\text{comp}}$ is the mass flow rate delivered by the compressor ($\text{kg/s}$)
- $\dot{m}_{\text{cyl}}$ is the mass flow inducted into the engine cylinders ($\text{kg/s}$)

---

### 3. Cylinder Air Mass Induction (Speed-Density Formulation)

Cylinder airflow follows the classic four-stroke speed-density relationship:

$$\dot{m}_{\text{cyl}} = \eta_v \cdot \rho_{\text{im}} \cdot V_d \cdot \frac{N}{120}$$

where:
- $V_d = 1.991 \times 10^{-3}\,\text{m}^3$ (total engine displacement volume)
- $N$ is engine rotational speed ($\text{RPM}$)
- $\rho_{\text{im}} = \frac{P_{\text{im}}}{R_{\text{air}} \cdot T_{\text{im}}}$ is charge air density ($\text{kg/m}^3$)
- $\eta_v$ is volumetric efficiency, parameterised as a function of speed and pressure:
  $$\eta_v = \eta_{v0} \cdot \left[1.0 - 0.08 \cdot \left(\frac{N - 2400}{2400}\right)^2\right] \cdot \left[1.0 + 0.04 \cdot \left(\frac{P_{\text{im}}}{P_{\text{amb}}} - 1.0\right)\right]$$
  with base volumetric efficiency $\eta_{v0} = 0.88$.

---

### 4. Turbocharger Boost Pressure & Compressor Mass Flow

Compressor delivery is computed from throttle lever angle ($\alpha_{\text{th}} \in [0, 100]$%), engine speed ($N$), turbocharger spool ratio ($s_{\text{turbo}}$), and ambient pressure ($P_{\text{amb}}$):

$$\Pi_c = 1.0 + \left(\Pi_{c,\max} - 1.0\right) \cdot \left(\frac{\alpha_{\text{th}}}{100}\right)^{1.2} \cdot s_{\text{turbo}} \cdot \min\left(1.0, \frac{N}{3000}\right)$$

where maximum pressure ratio $\Pi_{c,\max} = 3.05$ (corresponding to $3.10\,\text{bar}$ absolute MAP at sea level).

Compressor mass delivery matches cylinder induction at steady-state, with a transient filling lead:
$$\dot{m}_{\text{comp}} = \dot{m}_{\text{cyl,steady}} \cdot \left(\frac{\Pi_c \cdot P_{\text{amb}}}{P_{\text{im}}}\right)^{0.5}$$

---

### 5. Intercooler Heat Exchanger Effectiveness

Charge air leaving the compressor heats up due to isentropic compression:
$$T_{c,\text{out}} = T_{\text{amb}} \left[1.0 + \frac{1}{\eta_c} \left(\Pi_c^{\frac{\gamma - 1}{\gamma}} - 1.0\right)\right]$$
where $\eta_c = 0.74$ is compressor isentropic efficiency.

The air-to-air heat exchanger cools the charge air according to effectiveness $\epsilon_{\text{ic}} = 0.82$:
$$T_{\text{im}} = T_{c,\text{out}} - \epsilon_{\text{ic}} \cdot (T_{c,\text{out}} - T_{\text{amb}})$$

---

### 6. Statutory Pressure Limits (EASA TCDS E.200)

- **Maximum Manifold Pressure:** $3.10\,\text{bar}$ absolute (Takeoff limit, 5-minute duration).
- **Maximum Continuous MAP:** $2.85\,\text{bar}$ absolute (MCP climb / high cruise).
- **Minimum Manifold Pressure (Idle):** $0.95\,\text{bar}$ absolute (Un-throttled diesel idle baseline).
