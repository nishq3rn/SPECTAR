# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Mission Reliability Formulation & Survival Analysis
**Document ID:** `SPEC-DOC-151`  
**Classification:** Reliability Engineering & Scientific Computing  
**Subsystem:** Mission Reliability (`mission_reliability/reliability/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Scope & Honest Empirical Disclosure

As established in `SPEC-DOC-143`, **Engine Reliability $R(t)$** is the probability that the engine operates without in-flight shutdown (IFSD) over mission duration $t$.

**Crucial Aerospace Integrity Boundary:**
In general aviation and UAV operations, publicly available type certificates (EASA TCDS E.200) do NOT publish censored empirical time-to-failure series or proprietary manufacturer Weibull shape parameters for the Austro AE330.
Therefore, SPECTAR implements:
1. **Constant Failure Rate Exponential Model ($R(t) = e^{-\lambda t}$):** Labeled strictly as a baseline demonstration model using typical general aviation piston failure rates ($\lambda \approx 10^{-4}\text{ to } 10^{-5}\text{ failures/FH}$).
2. **Weibull Wear-out Model:** Two-parameter distribution $R(t) = \exp(-(t/\eta)^\beta)$ with configurable wear-out shape $\beta$ and characteristic life $\eta$.
3. **Condition-Based Reliability Projection (Primary Production Model):** Dynamically scales baseline hazard rate $\lambda(t)$ using real-time physical degradation and EHI decay:
   $$\lambda_{\text{effective}}(t) = \lambda_0 \times \exp\left(\gamma \times \frac{100.0 - \text{EHI}}{100.0} + \mu \times \left|\frac{d(\text{EHI})}{dt}\right|\right)$$
   Where $\gamma$ and $\mu$ are calibrated sensitivity parameters.

### 2. Failure Data Validation Guardrails

To prevent numerical garbage and unverified claims, `FailureDataValidator` enforces:
- Rejection of negative failure rates ($\lambda < 0$).
- Rejection of inverted survival probabilities ($R(t) \notin [0.0, 1.0]$).
- Rejection of invalid Weibull parameters ($\beta \le 0$, $\eta \le 0$).
- Explicit labeling of all calculated reliability metrics with their parameter provenance: `UNVERIFIED_DEMONSTRATION_ONLY` vs `CALIBRATED_FLEET_DATA`.

### 3. Implementation References
- Data Validator: [failure_data_validation.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/reliability/failure_data_validation.py)
- Survival Analysis: [survival_analysis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/reliability/survival_analysis.py)
- Reliability Model: [reliability_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/reliability/reliability_model.py)
- Model Configurations: [reliability_models.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/reliability_models.yaml)
