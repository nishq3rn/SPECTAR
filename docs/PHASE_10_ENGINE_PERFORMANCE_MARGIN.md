# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Engine Performance and Power Margin Analysis
**Document ID:** `SPEC-DOC-148`  
**Classification:** Propulsion Performance Engineering  
**Subsystem:** Mission Reliability (`mission_reliability/performance/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Power Margin Fundamentals

The Austro Engine AE330 is rated at:
- **Max Takeoff Power ($P_{\text{rated, TO}}$):** 132.0 kW (177.0 HP) at 3880 RPM (5-minute limit).
- **Max Continuous Power ($P_{\text{rated, MCP}}$):** 126.0 kW (169.0 HP) at 3880 RPM.

The engine's available power at any flight condition is a function of:
1. Turbocharger boost capability and wastegate health.
2. Density altitude lapse (ISA standard atmosphere derating above critical altitude $H_{\text{crit}} \approx 3500\text{ m}$).
3. Ambient temperature lapse (intercooler efficiency reduction at high $T_{\text{amb}}$).
4. Mechanical, injection, or thermal health deratings ($\delta_P$).

### 2. Quantitative Power Margin Formulation

For a mission segment requiring power $P_{\text{req}}$ at altitude $z$ and ambient temperature $T_{\text{amb}}$:
$$P_{\text{avail}}(z, T_{\text{amb}}) = P_{\text{rated}} \times \Phi_{\text{alt}}(z) \times \Phi_{\text{temp}}(T_{\text{amb}}) \times (1 - \delta_P)$$
Where:
- $\Phi_{\text{alt}}(z) = \max\left(0.70, 1.0 - 0.00003 \times \max(0, z - 3500)\right)$ (AE330 wastegate compensation maintains full manifold pressure up to ~3500 m).
- $\Phi_{\text{temp}}(T_{\text{amb}}) = \max\left(0.85, 1.0 - 0.003 \times \max(0, T_{\text{amb}} - 25.0)\right)$.

The absolute power margin is:
$$\Delta P_{\text{margin}} = P_{\text{avail}} - P_{\text{req}}\quad [\text{kW}]$$
The relative power margin is:
$$\Pi_{\text{margin}} = \frac{P_{\text{avail}} - P_{\text{req}}}{P_{\text{req}}} \times 100\%\quad [\%]$$

### 3. Safety Margin Thresholds
- **ROBUST ($> 20\%$ or $> 15\text{ kW}$):** Ample reserve for turbulent gusts, aggressive climb rates, and electrical payload generation.
- **ADEQUATE ($10\% - 20\%$):** Normal cruise and observation operations.
- **RESTRICTED ($0\% - 10\%$):** Margins are narrow; any sudden thermal surge or additional load will trigger airspeed/altitude decay.
- **DEFICIENT ($< 0\%$):** Engine cannot sustain segment requirements. Uncommanded descent or speed loss imminent.

### 4. Implementation References
- Calculator: [power_margin.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/performance/power_margin.py)
- Estimator: [performance_estimator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/performance/performance_estimator.py)
