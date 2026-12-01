# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Predictive Health Trends & Extrapolation Guardrails
**Document ID:** `SPEC-DOC-133`  
**Classification:** Prognostic Boundaries & Trend Extrapolation Guardrails  
**Subsystem:** Diagnostic Layer / Health Assessment (`diagnostics/health/health_assessor.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Scope & Strict Prohibition of Unverified RUL Claims

In industrial predictive maintenance, systems often attempt to output an exact remaining-useful-life (RUL) number (e.g. "42.5 hours remaining") even when lacking long-term run-to-failure fatigue records.
In Project SPECTAR:
- **Strict Scope Boundary:** RUL calculations are strictly prohibited unless verified run-to-failure lifecycle datasets are available.
- **Defensible Alternative:** Project SPECTAR replaces uncalibrated RUL guessing with **observable degradation velocity ($d(EHI)/dt$)** and **time-to-critical margin bounds ($t_{\text{crit}}$)** computed strictly over rolling telemetry windows.

---

### 2. Time-to-Critical Margin Formulation

When an engine exhibits persistent negative degradation velocity ($v_{\text{degradation}} < 0$), the time remaining before crossing the critical cutoff ($EHI = 40.0$) is calculated with conservative $95\%$ confidence bounds:

$$t_{\text{to\_critical}} = \frac{EHI(t) - 40.0}{|v_{\text{degradation}}| + \sigma_{\text{trend}}}$$

Where:
- $EHI(t)$ is the current composite health index.
- $v_{\text{degradation}}$ is the linear slope in EHI points per minute.
- $\sigma_{\text{trend}}$ is the standard error of the linear regression slope.

If $v_{\text{degradation}} \ge -0.5\,\text{pts/min}$, the trend is considered stable, and time-to-critical is reported as `STABLE / NOT_APPLICABLE`.

---

### 3. Dynamic Regressors & Short vs. Medium Horizon Tracking

The `TrendAnalyzer` evaluates two concurrent rolling horizons:
1. **Short Horizon ($10\,\text{seconds}$):** Detects immediate acute events (coolant hose burst, oil line rupture, rapid misfire).
2. **Medium Horizon ($60\,\text{seconds}$):** Evaluates thermal equilibrium creep, progressive filter clogging, or gradual oil viscosity breakdown.

---

### 4. Implementation Reference

Trend computation and degradation velocity tracking are executed in [diagnostics/temporal/trend_analysis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/temporal/trend_analysis.py) and integrated into assessments via [diagnostics/health/health_assessor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/health/health_assessor.py).
