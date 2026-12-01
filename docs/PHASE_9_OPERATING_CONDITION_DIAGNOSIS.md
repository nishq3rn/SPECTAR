# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Operating Condition-Aware Diagnostics & Transient Suppression
**Document ID:** `SPEC-DOC-125`  
**Classification:** Operational Flight Dynamics & Diagnostic Contextualization  
**Subsystem:** Diagnostic Layer / Temporal (`diagnostics/temporal/event_correlation.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Challenge of Operational Flight Regimes

Aero-piston engines undergo substantial thermodynamic and mechanical transitions during normal flight profiles:
1. **Ground Idle (890 RPM):** Low manifold pressure, minimal ram-air airflow, low thermal gradients. Radiator cooling efficiency is significantly reduced compared to flight.
2. **Takeoff / Climb (3880 RPM, Max Boost):** High fuel delivery, maximum thermal rejection, elevated oil and coolant temperatures. High acceleration transient.
3. **Cruise (2100 - 2400 RPM, Partial Boost):** Steady-state operation, stable thermal equilibrium, balanced air-fuel ratio. Optimal regime for residual observer evaluation.
4. **Descent / Flight Idle:** Low load, rapid thermal cooldown, potential shock-cooling transients.

Evaluating fixed thresholds without operating-condition awareness results in chronic false positives (e.g. flagging overheating during ground idle or boost deficit during throttle pull-back).

---

### 2. Operating Regime Identification Logic

The `EventCorrelator` in [diagnostics/temporal/event_correlation.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/event_correlation.py) categorizes the instantaneous flight regime:

$$\Delta N = |N_k - N_{k-1}|$$

$$\text{Regime} = \begin{cases} 
\text{TRANSIENT} & \text{if } \Delta N > 250\,\text{RPM} \lor (t - t_{\text{transient}}) < 3.0\,\text{s} \\
\text{GROUND\_IDLE} & \text{if } N < 1100\,\text{RPM} \\
\text{TAKEOFF\_CLIMB} & \text{if } N > 3500\,\text{RPM} \lor P_{\text{map}} > 2.20\,\text{bar} \\
\text{CRUISE} & \text{if } 1800 \le N \le 3500\,\text{RPM} \land P_{\text{map}} \le 2.20\,\text{bar} \\
\text{DESCENT} & \text{otherwise}
\end{cases}$$

---

### 3. Transient Suppression Policy

- **Thermal Observer Rules:** During `TRANSIENT` states, engine metal mass exhibits thermal inertia lag ($Q = m C_p \frac{dT}{dt}$). Steady-state radiator fouling rules are suppressed for $3.0\,\text{seconds}$ post-transient.
- **Boost / MAP Rules:** Rapid throttle closures cause temporary turbocharger lag / wastegate settling. Negative MAP residuals during rapid deceleration are marked `NEUTRAL` rather than `SUPPORTING` for intake restriction.
- **Vibration Rules:** Rapid RPM acceleration through propeller balance resonant nodes is filtered unless sustained for $\ge 3$ consecutive frames.

---

### 4. Verification

Operating regime awareness is validated in `tests/diagnostics/test_temporal_logic.py`, ensuring zero false alarms during simulated throttle steps.
