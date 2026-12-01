# PROJECT SPECTAR — SPECIFICATION DOCUMENT
## Document ID: SPEC-DOC-204
### Phase 13: End-to-End System Testing, Engineering Validation & Reliability Verification
#### Title: Mission-Reliability Validation, Power Margin Bounds & Fuel Reserve Analysis

---

### 1. Executive Summary & Mission Module Scope
The SPECTAR Mission Reliability Subsystem (`mission_reliability/`) translates real-time propulsion health into operational mission feasibility, power margin bounds, fuel endurance horizons, and Return-to-Base (RTB) advisories for MALE UAV flight profiles.

This specification documents the validation of:
- Independent calculation verification for power margins and fuel endurance
- Segment-aware flight profile timeline (6 operational flight stages)
- ICAO/EASA reserve fuel protection ($45\text{ minutes}$ reserve)
- Boundary condition resilience (missing inputs, invalid fuel capacity)
- Operational decision support vs. flight authorization boundaries

---

### 2. Independent Calculation Verification

#### 2.1 Power Margin Calculation & Altitude Degradation
$$\Delta P_{\text{margin}}(h, T) = P_{\text{available}}(h, T, \text{EHI}) - P_{\text{required}}(\text{segment})$$

Where $P_{\text{available}}$ accounts for turbocharger ceiling and thermodynamic health degradation:
$$P_{\text{available}} = P_{\text{rated}} \times \left(\frac{\text{EHI}}{100}\right) \times \min\left(1.0, \frac{\rho(h)}{\rho_{\text{crit}}}\right)$$

- **Test Condition (Loiter Segment at $12,000\text{ ft}$, ISA $+10^\circ\text{C}$):**
  - Engine Health Index $\text{EHI} = 95.0$
  - Austro AE330 Max Continuous Power $P_{\text{rated}} = 114.0\text{ kW}$
  - Available Power: $P_{\text{avail}} = 114.0 \times 0.95 \times 1.0 = 108.3\text{ kW}$
  - Required Loiter Power: $P_{\text{req}} = 81.3\text{ kW}$
  - **Theoretical Margin:** $\Delta P_{\text{margin}} = 108.3 - 81.3 = \mathbf{+27.0\text{ kW}}$
- **Model Output:** $+27.0\text{ kW}$ ($0.00\%$ discrepancy).
- **Pass/Fail:** **PASSED** (`power_margin` in benchmark results).

#### 2.2 Fuel Endurance & Reserve Depletion Horizon
$$t_{\text{endurance}} = \frac{V_{\text{usable\_fuel}} - V_{\text{reserve}}}{\dot{V}_{\text{fuel,burn}}}$$

- **Test Condition (Patrol Profile `MALE_UAV_PATROL_01`):**
  - Total Fuel Tank Capacity: $150.0\text{ L}$
  - Usable Fuel Remaining: $110.0\text{ L}$
  - Certified Mandatory Protected Reserve ($45\text{ min}$ at loiter burn rate $16.0\text{ L/h}$):
    $$V_{\text{reserve}} = 16.0 \times 0.75 = 12.0\text{ L}$$
  - Current Fuel Burn Rate: $16.8\text{ L/h}$
  - **Theoretical Usable Endurance:**
    $$t_{\text{endurance}} = \frac{110.0 - 12.0}{16.8} = \frac{98.0}{16.8} = \mathbf{5.833\text{ hours}}\ (5\text{h } 50\text{m})$$
- **Model Output:** $5.83\text{ hours}$, Reserve Breached: `False`.
- **Pass/Fail:** **PASSED** (`fuel_endurance` in benchmark results).

---

### 3. Flight Segment Aware Timeline Validation
The mission profile state machine (`mission_reliability/state_machine/`) tracks 6 discrete operational flight segments:

| Stage # | Flight Segment Name | Power Required | Duration | Critical Engine Constraint | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Engine Start & Taxi | $18.0\text{ kW}$ | $15\text{ min}$ | Oil Temp min $50^\circ\text{C}$ before takeoff | **PASSED** |
| **2** | Maximum Takeoff (TOP) | $132.0\text{ kW}$ | $5\text{ min}$ | Max 5-min limit; CHT $< 250^\circ\text{C}$ | **PASSED** |
| **3** | En-Route Climb (MCP) | $114.0\text{ kW}$ | $30\text{ min}$ | Coolant Temp $< 105^\circ\text{C}$ | **PASSED** |
| **4** | On-Station Loiter | $81.3\text{ kW}$ | $360\text{ min}$ | Minimum power surplus $> +15.0\text{ kW}$ | **PASSED** |
| **5** | En-Route Descent | $45.0\text{ kW}$ | $25\text{ min}$ | Shock cooling avoidance ($d(CHT)/dt$) | **PASSED** |
| **6** | Approach & Landing | $65.0\text{ kW}$ | $15\text{ min}$ | Immediate go-around power reserve | **PASSED** |

---

### 4. Boundary Tests & Failure Resilience
The mission module was tested against edge-case input parameters:
- **Zero or Negative Usable Fuel:** Ingestion of $V_{\text{fuel}} \le 0.0\text{ L}$ immediately flags `CRITICAL_EMERGENCY: ZERO_USABLE_FUEL` and generates an urgent RTB banner with zero divide caught safely.
- **Power Margin Deficit:** When simulated power margin drops below $0.0\text{ kW}$ (e.g., severe intercooler fouling at high altitude), the mission state transitions from `FEASIBLE` to `MARGINAL_DEFICIT`, advising immediate altitude descent.
- **Missing Environmental Inputs:** When ambient temperature or pressure is omitted from the request, the system applies standard ISA sea-level defaults ($15^\circ\text{C}$, $101.325\text{ kPa}$) and records an explicit `LIMITATION: DEFAULT_ATMOSPHERE_USED` warning in the assessment output.

---

### 5. Operational Decision Support Boundary Mandate
In strict compliance with aerospace safety regulations:
- SPECTAR mission reliability scores are categorized as **Operator Decision Support Only**.
- The system **never** claims autonomous flight authorization or override authority.
- All assessments clearly present input assumptions, uncertainty bounds ($\pm 1\sigma$), and data limitations on the GCS interface and in spoken voice responses.

---

### 6. Verification Verdict
All mission reliability, power margin, and fuel reserve formulas match independent theoretical calculations ($0.00\%$ discrepancy), handle boundary and negative margin scenarios robustly, and maintain appropriate decision-support boundaries.
