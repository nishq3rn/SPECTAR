# PROJECT SPECTAR — SPEC-DOC-093
## Physical Constraints, Safety Envelopes, and Boundary Clamping Specification
**Document ID:** SPEC-DOC-093  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Airworthiness & Systems Safety Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Constraint Enforcement Rationale

In real-world flight operations, sensor dropouts, transmission bitflips, calibration offsets, or non-physical model state extrapolations can produce non-physical quantities (e.g. negative fuel flow, negative absolute temperatures, or engine speeds exceeding mechanical burst limits). 

`SPEC-DOC-093` documents the multi-layered constraint validation and safety clamping framework implemented in [physical_constraints.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/constraints/physical_constraints.py) and [parameter_validation.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/constraints/parameter_validation.py).

---

### 2. Constraint Hierarchy

The constraint engine categorizes violations into three distinct tiers:

1. **Mathematical Inviolability Constraints (Severity: CRITICAL):**
   - Absolute thermodynamic non-negativity: $T > 0\,\text{K}$ ($-273.15\,^\circ\text{C}$).
   - Non-negative absolute pressure: $P_{\text{im}} \ge 0.05\,\text{bar}$.
   - Non-negative mass flow: $\dot{m}_{\text{fuel}} \ge 0.0$, $\dot{m}_{\text{air}} \ge 0.0$.
   - First Law energy non-negativity: $\dot{Q}_{\text{fuel}} \ge 0.0$.

2. **Physical Plausibility Constraints (Severity: CRITICAL):**
   - Engine overspeed: $N \le 4,500\,\text{RPM}$ (mechanical valvetrain float limit).
   - Manifold overboost: $P_{\text{im}} \le 3.50\,\text{bar}$ (intercooler hose burst limit).
   - Extreme thermal bounds: $T_{\text{cht}} \le 300\,^\circ\text{C}$, $T_{\text{oil}} \le 165\,^\circ\text{C}$.

3. **EASA TCDS E.200 Statutory Operational Limits (Severity: WARNING):**
   - Maximum Takeoff RPM: $3,880\,\text{RPM}$ (5-minute maximum).
   - Maximum Continuous RPM: $3,880\,\text{RPM}$.
   - Maximum Coolant Temperature: $105.0\,^\circ\text{C}$.
   - Maximum Oil Temperature: $140.0\,^\circ\text{C}$.
   - Maximum CHT: $250.0\,^\circ\text{C}$.
   - Minimum Oil Pressure (Normal Operation): $2.50\,\text{bar}$.
   - Minimum Oil Pressure (Idle): $0.90\,\text{bar}$.
   - Maximum Oil Pressure: $6.00\,\text{bar}$ (Normal), $6.50\,\text{bar}$ (Cold start).

---

### 3. Enforced Safety Clamping Limits

When a candidate state vector leaves the acceptable physical domain, `apply_safety_clamps()` applies smooth numerical bounds to preserve integrator stability while logging the violation:

| Channel | Clamped Range $[x_{\min}, x_{\max}]$ | Engineering Units | Failure Prevention Objective |
| :--- | :--- | :--- | :--- |
| **Engine Speed** | $[0.0, 4200.0]$ | $\text{RPM}$ | Prevents runaway rotordynamic ODE integration |
| **Manifold Pressure** | $[0.20, 3.40]$ | $\text{bar}$ | Prevents negative pressure logarithms or division by zero |
| **CHT** | $[-40.0, 290.0]$ | $^\circ\text{C}$ | Bounds thermal radiation / conduction heat fluxes |
| **Coolant Temp** | $[-40.0, 130.0]$ | $^\circ\text{C}$ | Prevents numerical divergence during freezing / overheating |
| **Oil Temp** | $[-40.0, 160.0]$ | $^\circ\text{C}$ | Bounds viscosity calculation limits |
| **Oil Pressure** | $[0.0, 7.00]$ | $\text{bar}$ | Prevents negative pressure or relief valve overflow |
| **Fuel Flow** | $[0.0, 45.0]$ | $\text{L/h}$ | Prevents un-physical negative fuel injection |
| **Thermal Efficiency**| $[0.0, 0.48]$ | — | Enforces Carnot thermodynamic limit |

---

### 4. Diagnostic Logging and Flag Propagation

Every violation appends a structured record:
```json
{
  "channel": "cylinder_head_temperature_c",
  "observed_value": 258.4,
  "limit_value": 250.0,
  "severity": "WARNING",
  "description": "Cylinder head temperature 258.4 C exceeds EASA TCDS limit (250.0 C)"
}
```
The state object carries `is_valid: bool = False` whenever a CRITICAL constraint is breached, and appends human-readable alerts into `constraint_flags`.
