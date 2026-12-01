# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Quantitative Operational Risk Assessment Methodology
**Document ID:** `SPEC-DOC-150`  
**Classification:** Aviation Safety & Risk Analysis  
**Subsystem:** Mission Reliability (`mission_reliability/risk/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Risk Matrix and Scoring Formulation

Standard aerospace safety analysis (e.g. ARP4761, MIL-STD-882E) evaluates risk as the intersection of Severity and Likelihood.

In SPECTAR, **Composite Risk Score ($S_{\text{risk}} \in [0, 100]$)** is computed from:
1. **Health Index Penalty ($S_{\text{health}}$):**
   $$S_{\text{health}} = 100.0 - \text{EHI}$$
2. **Compound Risk Contributors ($S_{\text{contrib}}$):**
   $$S_{\text{contrib}} = \min\left(100.0, \sum_{i} W(L_i) \times C_i\right)$$
   Where severity weight $W(L_i)$ is:
   - `CRITICAL`: 45.0
   - `HIGH`: 25.0
   - `MEDIUM`: 12.0
   - `LOW`: 5.0
3. **Power Margin Penalty ($S_{\text{margin}}$):**
   $$S_{\text{margin}} = \max\left(0.0, 50.0 \times \left(1.0 - \frac{\min_k(\Delta P_{\text{margin}, k})}{15.0}\right)\right)$$

The aggregate composite score is:
$$S_{\text{risk}} = 0.40 \times S_{\text{health}} + 0.40 \times S_{\text{contrib}} + 0.20 \times S_{\text{margin}}$$

### 2. Operational Risk Categories

The composite score maps directly to four standardized operational categories:
- **NOMINAL ($S_{\text{risk}} < 25.0$):** Engine operating within expected physical margins. No significant constraints.
- **ELEVATED ($25.0 \le S_{\text{risk}} < 50.0$):** Non-critical subsystem anomalies or mild thermal degradation detected. Caution advised; monitor trends.
- **HIGH ($50.0 \le S_{\text{risk}} < 75.0$):** Compounding degradations or severe power derating. Mission modification or altitude reduction recommended.
- **CRITICAL ($S_{\text{risk}} \ge 75.0$):** Severe loss of lubrication, uncontrolled thermal runaway, or critical segment power deficit. Abort mission or divert immediately.

### 3. FMEA Cross-Referencing

To ensure aerospace explainability, risk scoring is backed by the Failure Mode and Effects Analysis (FMEA) engine (`fmea_engine.py`). For each active contributor, the FMEA database provides:
- Failure Mode Identification & Category
- Root Cause Description
- Operational Effect on Aircraft
- Recommended Crew / Ground Station Action

### 4. Implementation References
- Assessor: [risk_assessor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/risk/risk_assessor.py)
- FMEA Engine: [fmea_engine.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/risk/fmea_engine.py)
