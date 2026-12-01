# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Fuel Consumption Integration and Remaining Endurance Analysis
**Document ID:** `SPEC-DOC-147`  
**Classification:** Propulsion Thermodynamics & Mission Planning  
**Subsystem:** Mission Reliability (`mission_reliability/fuel/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Mathematical Formulation of Fuel Consumption

Instantaneous fuel flow rate $\dot{V}_{\text{fuel}}(t)$ (in L/h) is acquired via telemetry channel `fuel_flow_lph`.
Total consumed fuel volume $V_{\text{consumed}}$ over interval $[t_0, t_k]$ is calculated using composite trapezoidal numerical integration:
$$V_{\text{consumed}} = \sum_{i=1}^{k} \frac{\dot{V}_{\text{fuel}}(t_{i-1}) + \dot{V}_{\text{fuel}}(t_i)}{2} \times \frac{t_i - t_{i-1}}{3600}$$
Mass consumption $m_{\text{consumed}}$ is calculated via certified Jet A-1 standard density $\rho = 840.0\text{ kg/m}^3$:
$$m_{\text{consumed}} = V_{\text{consumed}} \times 10^{-3} \times \rho$$

### 2. Remaining Endurance Estimation

Given usable fuel quantity $Q_{\text{usable}} = Q_{\text{current}} - Q_{\text{reserve}}$ (where $Q_{\text{reserve}}$ defaults to 15.0 L per standard UAV 45-minute reserve guidelines):
1. **Instantaneous Endurance ($T_{\text{endur, inst}}$):**
   $$T_{\text{endur, inst}} = \frac{Q_{\text{usable}}}{\dot{V}_{\text{fuel, current}}}$$
2. **Segment-Budgeted Endurance ($T_{\text{endur, budget}}$):**
   Accumulates fuel burn across planned subsequent flight segments using segment power and calibrated Brake Specific Fuel Consumption (BSFC, nominal 215 g/kWh for Austro AE330).
3. **Degraded Consumption Penalty:**
   Under active injector or compression faults, $\dot{V}_{\text{fuel}}$ is scaled by the health penalty factor $(1 + \delta_{\text{burn}})$.

### 3. Handling Missing Airframe Fuel Parameters

In compliance with the Parameter Availability Registry (`SPEC-DOC-142`):
- If the mission profile does NOT configure `fuel_capacity_l` (because aircraft fuel tanks vary widely across airframes e.g. DA42 vs Heron UAV), endurance calculation returns `UNAVAILABLE_AIRFRAME_SPEC`.
- SPECTAR never fabricates a default fuel tank capacity. It explicitly flags the status and provides instantaneous consumption rates to the operator.

### 4. Implementation References
- Integrator: [fuel_consumption.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/fuel/fuel_consumption.py)
- Endurance Estimator: [endurance_estimator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/fuel/endurance_estimator.py)
