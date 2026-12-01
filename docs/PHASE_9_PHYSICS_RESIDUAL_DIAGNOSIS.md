# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Physics Observer Residual Integration & Innovation Statistics
**Document ID:** `SPEC-DOC-126`  
**Classification:** Analytical Redundancy & Thermodynamic Observer Diagnostics  
**Subsystem:** Diagnostic Layer / Evidence Collection (`diagnostics/evidence/evidence_collector.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Thermodynamic Observer Residuals

Phase 7 developed the computational core of the Austro AE330 digital twin (`DigitalTwinCore`), generating deterministic estimates of nominal engine variables $\hat{y}_i$.
Phase 9 ingests these outputs to calculate the raw observer innovation:

$$r_i(t) = y_{\text{obs}, i}(t) - \hat{y}_i(t)$$

And the normalized $z$-score innovation:

$$z_i(t) = \frac{r_i(t)}{\sigma_i}$$

Where $\sigma_i$ represents the baseline standard deviation of observation noise under nominal operating conditions.

---

### 2. Physical Residual Mapping Table

| Physical Variable | Observer Residual $r_i$ | Normal Sigma $\sigma_i$ | Diagnostic Breach Threshold | Target Fault Mode |
| :--- | :--- | :--- | :--- | :--- |
| Coolant Temperature | $T_{\text{coolant, obs}} - T_{\text{coolant, twin}}$ | $1.2^\circ\text{C}$ | $> +6.0^\circ\text{C}$ ($z > +5.0$) | `FAULT_RAD_FOULING` |
| Oil Temperature | $T_{\text{oil, obs}} - T_{\text{oil, twin}}$ | $1.5^\circ\text{C}$ | $> +8.0^\circ\text{C}$ ($z > +5.3$) | `FAULT_OIL_OVERHEAT` |
| Oil Pressure | $P_{\text{oil, obs}} - P_{\text{oil, twin}}$ | $0.18\,\text{bar}$ | $< -0.60\,\text{bar}$ ($z < -3.3$) | `FAULT_OIL_PRESS_LOSS` |
| Manifold Pressure | $P_{\text{map, obs}} - P_{\text{map, twin}}$ | $0.05\,\text{bar}$ | $< -0.20\,\text{bar}$ ($z < -4.0$) | `FAULT_INTAKE_RESTRICTION` |
| Fuel Mass Flow | $\dot{V}_{\text{fuel, obs}} - \dot{V}_{\text{fuel, twin}}$ | $0.40\,\text{L/h}$ | $> +1.50\,\text{L/h}$ ($z > +3.75$) | `FAULT_INJECTOR_COKING` |
| Indicated Torque | $\tau_{\text{ind, obs}} - \tau_{\text{ind, twin}}$ | $8.0\,\text{Nm}$ | $< -35.0\,\text{Nm}$ ($z < -4.37$) | `FAULT_CYLINDER_MISFIRE` |

---

### 3. Dual-Polarity Evidence Attribution

A critical innovation of Project SPECTAR's diagnostic layer is **Dual-Polarity Evidence Generation**:
- **Supporting Evidence ($z > z_{\text{thresh}}$):** Indicates active degradation and contributes positive mass/odds toward the fault hypothesis.
- **Conflicting Evidence ($|z| \le 1.0$):** When an observer residual is within normal statistical bounds ($|z| \le 1.0$), it is emitted as `CONFLICTING` evidence against related fault modes. For instance, if an AI classifier suspects `FAULT_RAD_FOULING`, but the coolant temperature residual is $z = +0.2$, the physics twin generates conflicting evidence, dampening false alarms.

---

### 4. Implementation Reference

Implemented in [diagnostics/evidence/evidence_collector.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/evidence/evidence_collector.py) within `EvidenceCollector.collect_from_physics_twin()`.
