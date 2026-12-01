# PROJECT SPECTAR — SPEC-DOC-090
## Flight Operating Environment, Atmospheric Reduction, and Ram Air Cooling Specification
**Document ID:** SPEC-DOC-090  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Systems Environment Specification  
**Standard:** ICAO International Standard Atmosphere (ISA 1976 / ISO 2533)

---

### 1. Overview and MALE UAV Flight Envelope

Medium-Altitude Long-Endurance (MALE) UAV platforms (e.g. general surveillance, border patrol, maritime reconnaissance) operate across wide altitude, pressure, and temperature extremes:
- **Operating Altitude:** Sea level up to $18,000\,\text{ft}$ ($5,486\,\text{m}$) service ceiling.
- **Ambient Static Pressure:** $101.3\,\text{kPa}$ ($1.013\,\text{bar}$) down to $50.5\,\text{kPa}$ ($0.505\,\text{bar}$).
- **Ambient Static Temperature:** $-30\,^\circ\text{C}$ to $+45\,^\circ\text{C}$ (ISA $-15\,^\circ\text{C}$ to ISA $+30\,^\circ\text{C}$).
- **Airspeed Envelope:** $0\,\text{m/s}$ (ground runup) to $70\,\text{m/s}$ ($136\,\text{KTAS}$ high cruise).

`SPEC-DOC-090` defines the atmospheric reduction equations and ram-air cooling heat transfer models implemented in [atmospheric_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/environment/atmospheric_model.py) and [operating_conditions.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/environment/operating_conditions.py).

---

### 2. Standard Atmospheric Reduction Formulations (ISA 1976)

#### 2.1 Troposphere ($0 \le h \le 11,000\,\text{m}$)
Within the troposphere, static temperature decreases linearly at a constant lapse rate $L = 0.0065\,\text{K/m}$:

$$T_{\text{isa}}(h) = T_0 - L \cdot h = 288.15 - 0.0065 \cdot h \quad [\text{K}]$$

Static pressure follows the hydrostatic equilibrium and ideal gas law:

$$P_{\text{amb}}(h) = P_0 \cdot \left(\frac{T_{\text{isa}}(h)}{T_0}\right)^{\frac{g_0}{R_{\text{air}} \cdot L}} = 101325 \cdot \left(1.0 - \frac{0.0065 \cdot h}{288.15}\right)^{5.25588} \quad [\text{Pa}]$$

Static air density:
$$\rho_{\text{amb}}(h) = \frac{P_{\text{amb}}(h)}{R_{\text{air}} \cdot T(h)} \quad [\text{kg/m}^3]$$

where:
- $P_0 = 101,325\,\text{Pa}$ ($1.01325\,\text{bar}$)
- $T_0 = 288.15\,\text{K}$ ($+15.0\,^\circ\text{C}$)
- $g_0 = 9.80665\,\text{m/s}^2$
- $R_{\text{air}} = 287.05\,\text{J/(kg}\cdot\text{K)}$

#### 2.2 Non-Standard Day Offset ($\Delta T_{\text{isa}}$)
For non-standard thermal conditions:
$$T(h) = T_{\text{isa}}(h) + \Delta T_{\text{isa}}$$
Density recalculates accordingly using the corrected ambient temperature.

---

### 3. Dynamic Ram Pressure and Ram Air Heat Transfer Enhancement

In forward UAV flight, the radiator and intercooler cooling ducts benefit from ram dynamic pressure:

$$q_{\text{dyn}} = \frac{1}{2} \rho_{\text{amb}} \cdot V_{\text{ias}}^2 \quad [\text{Pa}]$$

The convective heat transfer coefficient of the radiator matrix ($U_{\text{rad}}$) scales with airspeed:

$$U_{\text{rad,eff}} = U_{\text{rad,base}} \cdot f_{\text{ram}}$$

$$f_{\text{ram}} = 1.0 + 0.020 \cdot V_{\text{ias}} \quad (V_{\text{ias}} \text{ in m/s})$$

At $V_{\text{ias}} = 50\,\text{m/s}$ ($97\,\text{KTAS}$ cruise), $f_{\text{ram}} = 2.0$, doubling convective heat rejection capacity compared to static ground idle.

---

### 4. Turbocharger Critical Altitude and High-Altitude Derating

The Austro AE330 wastegate controller maintains maximum continuous boost pressure up to the engine critical altitude ($h_{\text{crit}} \approx 4,267\,\text{m} / 14,000\,\text{ft}$):
- Below $h_{\text{crit}}$: Full rated takeoff ($132\,\text{kW}$) and MCP ($126\,\text{kW}$) available.
- Above $h_{\text{crit}}$: Turbocharger reaches maximum permissible compressor speed and wastegate closure limit. Available MAP decreases proportionally to ambient pressure ratio:
  $$P_{\text{im,avail}}(h) = P_{\text{im,max}} \cdot \left(\frac{P_{\text{amb}}(h)}{P_{\text{amb}}(h_{\text{crit}})}\right) \quad (\text{for } h > h_{\text{crit}})$$
- This matches certified flight manual data where service ceiling is constrained by exhaust gas turbine thermal limits ($T_{\text{egt}} \le 850\,^\circ\text{C}$).
