# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Probability, Epistemic Uncertainty, and Assessment Bounds
**Document ID:** `SPEC-DOC-152`  
**Classification:** Uncertainty Quantification & Scientific Computing  
**Subsystem:** Mission Reliability (`mission_reliability/assessment/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Distinction Between Aleatoric and Epistemic Uncertainty

In mission reliability assessments:
- **Aleatoric Uncertainty:** Inherent stochastic variation in physical parameters (e.g. ambient wind gusts, fuel energy content variation $\pm 2\%$, ambient lapse rate fluctuations).
- **Epistemic Uncertainty:** Lack of knowledge or missing information (e.g. uncalibrated airframe weight, missing aircraft fuel capacity, unmonitored sensors, degraded telemetry channels).

SPECTAR's `MissionUncertaintyEngine` quantifies overall mission uncertainty:
$$U_{\text{mission}} = 1.0 - (1.0 - U_{\text{engine}}) \times (1.0 - U_{\text{sensors}}) \times (1.0 - U_{\text{airframe}}) \in [0.0, 1.0]$$

### 2. Uncertainty Penalty Breakdown

1. **Engine Health Diagnostic Uncertainty ($U_{\text{engine}}$):**
   Inherited directly from Phase 9 `HealthUncertaintyTracker`. High residual noise or conflicting evidence elevates $U_{\text{engine}}$.
2. **Sensor Starvation Uncertainty ($U_{\text{sensors}}$):**
   Each missing, stuck, or noisy critical telemetry channel (e.g. oil pressure, coolant temp) adds a calibrated penalty:
   $$U_{\text{sensors}} = \min\left(0.60, \sum_{c \in \text{degraded}} w_c\right)$$
3. **Airframe Specification Uncertainty ($U_{\text{airframe}}$):**
   - Missing fuel capacity: $+0.25$ penalty.
   - Missing cruise speed: $+0.15$ penalty.
   - Missing empty weight: $+0.10$ penalty.

### 3. Impact on Mission Assessment Bounds

When $U_{\text{mission}} > 0.40$:
- The mission assessment state transitions to `ASSESSMENT_WITH_LIMITATIONS`.
- If $U_{\text{mission}} > 0.70$ (e.g. multiple critical sensors lost), the state transitions to `INDETERMINATE`, warning the commander that health state cannot be reliably confirmed.

### 4. Implementation References
- Uncertainty Engine: [mission_uncertainty.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/assessment/mission_uncertainty.py)
- Assessor Integration: [mission_assessor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/assessment/mission_assessor.py)
