# PROJECT SPECTAR — SPEC-DOC-096
## Standard Engine Operating Regimes and Test Scenarios Specification
**Document ID:** SPEC-DOC-096  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Flight Operations & Engine Test Regime Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Scenario Validation Objectives

To rigorously verify the physics-based digital twin, the system must execute standardized engine test scenarios reproducing the full flight envelope of a MALE UAV. These scenarios serve as reproducible benchmark profiles for dynamic response analysis, thermal soak evaluation, and residual engine verification.

`SPEC-DOC-096` defines the four standard benchmark scenarios implemented in [simulation_runner.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/simulation_runner.py).

---

### 2. Standard Benchmark Regimes

#### 2.1 Scenario 1: Stabilized Ground Idle (`ground_idle`)
- **Objective:** Verify low-speed rotordynamic stability, un-throttled intake breathing, and idle oil pressure.
- **Flight Phase:** Pre-flight engine warm-up on runway apron.
- **Throttle Setting:** $\alpha_{\text{th}} = 0.0\%$ (Idle stop).
- **Target Speed:** $890.0\,\text{RPM}$ ($\pm 20\,\text{RPM}$).
- **Nominal Physics States:**
  - Manifold Pressure: $0.98 - 1.02\,\text{bar}$ (un-boosted ambient).
  - Brake Power: $4.5 - 5.5\,\text{kW}$ (idle parasitic load).
  - Fuel Flow: $2.6 - 3.0\,\text{L/h}$.
  - Oil Pressure: $2.4 - 2.8\,\text{bar}$ (above EASA $0.90\,\text{bar}$ minimum).
  - CHT: $80 - 90\,^\circ\text{C}$.

#### 2.2 Scenario 2: Dynamic Throttle Steps (`throttle_step`)
- **Objective:** Evaluate intake manifold filling time constants, rotordynamic angular acceleration, and turbocharger lag.
- **Flight Phase:** Ground runup and dynamic throttle response verification.
- **Timeline:**
  - $t = 0\,\text{s}$ to $5\,\text{s}$: Ground idle ($0\%$).
  - $t = 5\,\text{s}$ to $25\,\text{s}$: Rapid throttle step to $50\%$ cruise power.
  - $t = 25\,\text{s}$ to $60\,\text{s}$: Rapid throttle step to $100\%$ takeoff power.
- **Nominal Dynamic Responses:**
  - Manifold filling time constant $\tau_{\text{map}} \approx 0.12\,\text{s}$.
  - Rotational acceleration $\frac{d\omega}{dt} \approx 45 - 65\,\text{rad/s}^2$ ($430 - 620\,\text{RPM/s}$).
  - No numerical ringing or negative pressures during abrupt transients.

#### 2.3 Scenario 3: Full Takeoff & Climb Profile (`takeoff_climb`)
- **Objective:** Validate EASA 5-minute takeoff rating transitions to Max Continuous Power (MCP).
- **Flight Phase:** Runway roll, rotation, obstacle clearance, and en-route climb.
- **Timeline:**
  - $t = 0\,\text{s}$ to $5\,\text{s}$: Taxi and line-up ($20\%$ throttle, $1500\,\text{RPM}$).
  - $t = 5\,\text{s}$ to $25\,\text{s}$: Full rated takeoff power ($100\%$ throttle, $3880\,\text{RPM}, 132\,\text{kW}$).
  - $t = 25\,\text{s}$ to $60\,\text{s}$: Max Continuous Power climb ($92\%$ throttle, $126\,\text{kW}$).
- **Nominal Physics States:**
  - Takeoff MAP: $3.05 - 3.10\,\text{bar}$ absolute.
  - Takeoff Fuel Flow: $37.5 - 39.0\,\text{L/h}$.
  - Takeoff CHT: climbs progressively toward $165 - 180\,^\circ\text{C}$.
  - Coolant Temperature: regulated at $88 - 94\,^\circ\text{C}$ by thermostat.

#### 2.4 Scenario 4: Maximum Continuous Thermal Soak (`thermal_soak`)
- **Objective:** Validate long-term thermal equilibrium and cooling system heat balance.
- **Flight Phase:** Sustained maximum climb under hot-day conditions ($+35\,^\circ\text{C}$ ambient).
- **Throttle Setting:** $100\%$ sustained for $\ge 300\,\text{seconds}$.
- **Verification Criteria:**
  - CHT stabilizes asymptotically below the EASA $250.0\,^\circ\text{C}$ structural limit ($T_{\text{cht,asymptote}} \approx 195 - 205\,^\circ\text{C}$).
  - Coolant stabilizes below $102.0\,^\circ\text{C}$ (EASA limit $105.0\,^\circ\text{C}$).
  - Oil stabilizes below $118.0\,^\circ\text{C}$ (EASA limit $140.0\,^\circ\text{C}$).
  - Radiator heat rejection balances combustion and friction heat inputs within $1.5\%$.
