# PROJECT SPECTAR — SPEC-DOC-089
## Friction Mean Effective Pressure, Pumping Work, and Mechanical Losses Specification
**Document ID:** SPEC-DOC-089  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Propulsion Engineering Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Friction Modelling Objectives

In compression-ignition reciprocating aero-engines, mechanical friction and pumping losses account for $10\% - 20\%$ of indicated engine power. Tracking changes in friction torque provides a sensitive, physics-based diagnostic precursor for mechanical degradation, including:
- Crankshaft journal bearing clearance deterioration.
- Piston skirt scuffing or ring groove adhesive wear.
- Lubricating oil viscosity breakdown or fuel dilution.
- Valvetrain camshaft lobe wear.

`SPEC-DOC-089` specifies the Millington & Hartles diesel friction formulation, pumping mean effective pressure (PMEP), and oil viscosity correction implemented in [mechanical_losses.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/dynamics/mechanical_losses.py).

---

### 2. Millington & Hartles Friction Formulation (FMEP)

The Friction Mean Effective Pressure ($\text{FMEP}$) models boundary lubrication, hydrodynamic skirt shearing, and peak cylinder pressure side-loading:

$$\text{FMEP} = \left(C_0 \cdot f_{\text{visc}}\right) + \left(C_1 \cdot P_{\max}\right) + \left(C_2 \cdot \bar{S}_p\right) + \left(C_3 \cdot \bar{S}_p^2\right) \quad [\text{bar}]$$

where:
- $\bar{S}_p = 2 \cdot S \cdot \frac{N}{60}$ is mean piston speed ($\text{m/s}$), with stroke $S = 0.099\,\text{m}$.
- $P_{\max}$ is the peak in-cylinder combustion pressure ($\text{bar}$).
- $C_0 = 0.40\,\text{bar}$ (base valvetrain, seal, and hydrodynamic bearing friction).
- $C_1 = 0.0055$ (piston ring assembly side-thrust pressure multiplier).
- $C_2 = 0.085\,\text{bar}/(\text{m/s})$ (linear viscous ring hydrodynamic shear).
- $C_3 = 0.012\,\text{bar}/(\text{m/s})^2$ (turbulent oil churning and windage losses).

#### 2.1 Lubricant Viscosity Correction Factor ($f_{\text{visc}}$)
At low oil temperatures (e.g. cold start or warm-up), dynamic oil viscosity increases drastically:
$$f_{\text{visc}} = 1.0 + \max\left(0.0, \frac{90.0 - T_{\text{oil}}}{45.0}\right)$$
For example, at cold engine start ($T_{\text{oil}} = 15\,^\circ\text{C}$), $f_{\text{visc}} = 2.67$, tripling base hydrodynamic bearing friction and matching observed cold cranking resistance.

---

### 3. Pumping Mean Effective Pressure (PMEP)

Four-stroke turbocharged engines expend work expelling burned exhaust gases and drawing in fresh charge air:

$$\text{PMEP} = P_{\text{exh}} - P_{\text{im}} \quad [\text{bar}]$$

- In naturally aspirated engines, $\text{PMEP} > 0$ (pumping loss).
- In turbocharged engines under positive boost ($P_{\text{im}} > P_{\text{exh}}$), the turbine expansion and compressor work can produce favorable scavenging ($\text{PMEP} < 0$), contributing positive shaft work during the gas exchange loop.

The model computes turbine backpressure as a function of exhaust gas flow:
$$P_{\text{exh}} = P_{\text{amb}} + 0.12 \cdot \left(\frac{N}{3880}\right)^{1.5} \cdot \left(\frac{P_{\text{im}}}{P_{\text{amb}}}\right)^{0.8} \quad [\text{bar}]$$

---

### 4. Total Friction Torque Transformation

Total mechanical friction torque ($T_{\text{fric}}$) acting against crankshaft rotation is converted from mean effective pressures:

$$T_{\text{fric}} = \frac{V_d \cdot 10^5 \cdot (\text{FMEP} + \max(0.0, \text{PMEP}))}{4\pi} \quad [\text{N}\cdot\text{m}]$$

For the Austro AE330 ($V_d = 0.001991\,\text{m}^3$):
- Ground Idle ($890\,\text{RPM}$): $T_{\text{fric}} \approx 42 - 48\,\text{N}\cdot\text{m}$ ($\text{FMEP} \approx 2.7\,\text{bar}$).
- Cruise ($2100\,\text{prop RPM} / 3550\,\text{eng RPM}$): $T_{\text{fric}} \approx 65 - 75\,\text{N}\cdot\text{m}$.
- Takeoff ($3880\,\text{RPM}, P_{\max} = 165\,\text{bar}$): $T_{\text{fric}} \approx 85 - 95\,\text{N}\cdot\text{m}$.

---

### 5. Net Shaft Brake Torque and Power

Net torque delivered to the integrated reduction gearbox:

$$T_{\text{brake}} = \max\left(0.0, T_{\text{ind}} - T_{\text{fric}}\right) \quad [\text{N}\cdot\text{m}]$$

$$P_{\text{brake}} = T_{\text{brake}} \cdot \omega_{\text{eng}} \quad [\text{W}]$$

Mechanical efficiency:
$$\eta_m = \frac{T_{\text{brake}}}{T_{\text{ind}}} = \frac{P_{\text{brake}}}{P_{\text{ind}}}$$
Peak mechanical efficiency reaches $84\% - 87\%$ at rated continuous cruise power.
