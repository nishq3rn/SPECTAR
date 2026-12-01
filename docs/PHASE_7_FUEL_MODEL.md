# PROJECT SPECTAR — SPEC-DOC-088
## Common-Rail Fuel Injection, Fuel Density, and Energy Release Specification
**Document ID:** SPEC-DOC-088  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Propulsion Engineering Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Fuel Injection Architecture

The Austro Engine AE330 uses a high-pressure common-rail fuel injection system (Bosch CP4 derivative) operating at injection pressures up to 1,600 bar. In contrast to automotive diesels tuned for street emissions cycles, an aero-diesel engine operates for hours at high continuous power settings on aviation kerosene (Jet A-1 / Jet A, ASTM D1655).

`SPEC-DOC-088` specifies the fuel injection mass flow conversion, temperature-dependent Jet A-1 fuel density, equivalence ratio formulation, and chemical energy release models implemented in [fuel_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/fuel/fuel_model.py) and [fuel_energy.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/fuel/fuel_energy.py).

---

### 2. Fuel Specifications and Properties

| Parameter | Standard / Value | Engineering Unit | Regulatory / Operational Note |
| :--- | :--- | :--- | :--- |
| **Primary Fuel** | Jet A-1 / Jet A | — | ASTM D1655 / DEF STAN 91-091 |
| **Alternate Fuel** | Diesel (EN 590) | — | Permitted with cold-flow additive limits |
| **Reference Density ($\rho_{15}$)** | $840.0$ | $\text{kg/m}^3$ | At $15\,^\circ\text{C}$ standard temperature |
| **Thermal Expansion ($\beta_f$)** | $-0.00087$ | $1/^\circ\text{C}$ | Linear density correction |
| **Lower Heating Value ($\text{LHV}$)** | $43.10 \times 10^6$ | $\text{J/kg}$ | $43.1\,\text{MJ/kg}$ gravimetric energy |
| **Stoichiometric AFR** | $14.50$ | — | Chemically neutral combustion |

#### 2.1 Temperature-Dependent Fuel Density Correction
$$\rho_{\text{fuel}}(T_f) = \rho_{15} \cdot \left[1.0 + \beta_f \cdot (T_f - 15.0)\right]$$
Clamped to the ASTM certified range $[750.0, 890.0]\,\text{kg/m}^3$.

---

### 3. Fuel Mass Flow and Flow Rate Conversion

Telemetry channels report fuel flow in volumetric liters per hour ($\text{L/h}$). The physics engine requires instantaneous mass flow rate ($\text{kg/s}$):

$$\dot{m}_{\text{fuel}} = \frac{\dot{V}_{\text{fuel}} \cdot \rho_{\text{fuel}}}{3.60 \times 10^6} \quad [\text{kg/s}]$$

$$\dot{V}_{\text{fuel}} = \frac{\dot{m}_{\text{fuel}} \cdot 3.60 \times 10^6}{\rho_{\text{fuel}}} \quad [\text{L/h}]$$

---

### 4. Expected Fuel Flow Map (EASA TCDS E.200 Baseline)

In the Austro AE330, fuel delivery is electronically scheduled by redundant dual-channel FADEC units based on power lever angle (PLA / throttle position $\alpha_{\text{th}}$), engine speed ($N$), and boost pressure ($P_{\text{im}}$):

$$\dot{V}_{\text{fuel,exp}} = \dot{V}_{\text{idle}} + \left(\dot{V}_{\text{takeoff}} - \dot{V}_{\text{idle}}\right) \cdot \left(\frac{\alpha_{\text{th}}}{100}\right)^{1.35} \cdot \left(\frac{N}{3880}\right)^{0.5} \cdot \left(\frac{P_{\text{im}}}{3.10}\right)^{0.4}$$

where:
- $\dot{V}_{\text{idle}} = 2.80\,\text{L/h}$ (stabilized warm ground idle at $890\,\text{RPM}$)
- $\dot{V}_{\text{takeoff}} = 38.50\,\text{L/h}$ (certified full rated takeoff power $132\,\text{kW}$ at $3880\,\text{RPM}$)
- Cruise fuel flow: $18.5 - 24.0\,\text{L/h}$ ($50\% - 65\%$ power)

---

### 5. Equivalence Ratio and Smoke Limits

The fuel-air equivalence ratio $\phi$ governs soot formation, combustion efficiency, and peak combustion temperatures:

$$\text{AFR} = \frac{\dot{m}_{\text{air}}}{\dot{m}_{\text{fuel}}}$$

$$\phi = \frac{\text{AFR}_{\text{stoich}}}{\text{AFR}} = \frac{14.50}{\text{AFR}}$$

- **Nominal Lean Cruise:** $\phi \approx 0.40 - 0.55$ ($\text{AFR} \approx 26 - 36$)
- **Takeoff Full Power:** $\phi \approx 0.65 - 0.75$ ($\text{AFR} \approx 19 - 22$)
- **FADEC Smoke Limit:** $\phi \le 0.82$ (prevents turbocharger coking and injector tip fouling)

---

### 6. Thermal Efficiency & Brake Specific Fuel Consumption (BSFC)

1. **Total Chemical Energy Release Rate:**
   $$\dot{Q}_{\text{fuel}} = \dot{m}_{\text{fuel}} \cdot \text{LHV} \quad [\text{W}]$$

2. **Brake Thermal Efficiency ($\eta_{\text{th}}$):**
   $$\eta_{\text{th}} = \frac{P_{\text{brake}}}{\dot{Q}_{\text{fuel}}} = \frac{P_{\text{brake}}}{\dot{m}_{\text{fuel}} \cdot \text{LHV}}$$
   Peak thermal efficiency of the Austro AE330 reaches $39.5\%$ at best-economy cruise ($2100\,\text{propeller RPM}$).

3. **Brake Specific Fuel Consumption ($\text{BSFC}$):**
   $$\text{BSFC} = \frac{\dot{m}_{\text{fuel}} \cdot 3.60 \times 10^6}{P_{\text{brake,kW}}} \quad [\text{g/(kW}\cdot\text{h)}]$$
   - Minimum BSFC (best economy): $215.0\,\text{g/(kW}\cdot\text{h)}$
   - Maximum Takeoff BSFC: $235.0\,\text{g/(kW}\cdot\text{h)}$
   - Ground Idle BSFC: $\approx 500.0\,\text{g/(kW}\cdot\text{h)}$ (due to low mechanical shaft work)
