# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Predictive Health Trends & Uncertainty Interface
**Document ID:** `SPEC-DOC-168`  
**Classification:** Predictive Maintenance & Prognostics  
**Subsystem:** Prognostics Module (`frontend/src/pages/PredictiveAnalysisPage.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Functional Scope

The **Predictive Analysis Interface** displays the forward projection of engine degradation and innovation residual trajectories without inventing arbitrary Remaining Useful Life (RUL) countdowns.

### 2. Physical Trend Visualization

The interface plots three distinct operational trends:
1. **Innovation Residual Drift:** Long-term drift in baseline residuals (e.g. progressive intercooler delta-P increase signaling gradual fouling).
2. **Health Degradation Velocity ($d(EHI)/dt$):** Rate of health index decay per hour of operation.
3. **Condition-Based Margin Projection:** Forward projection of EHI across remaining planned flight duration:
   $$\text{EHI}_{\text{projected}}(t_{\text{end}}) = \text{EHI}_{\text{current}} + \left(\frac{d(\text{EHI})}{dt}\right) \times \Delta t_{\text{remaining}}$$

### 3. Clear Visual Categorization

To maintain strict scientific integrity, the chart employs distinct visual treatments:
- **Historical Measurements (Solid Blue Line):** Ground-truth recorded telemetry from flight logs.
- **Current Instantaneous State (Cyan Pulsing Dot):** Latest verified digital twin state.
- **Analytical Physics Estimate (Dashed Indigo Line):** Nominal expected healthy state.
- **Forward Trend Projection (Dotted Amber Line):** Condition-based linear degradation extrapolation.
- **Uncertainty Envelope (Translucent Shaded Band):** Compounded aleatoric and epistemic uncertainty margins.

If empirical run-to-failure datasets are unavailable for a specific component, the interface explicitly notes:
`STATISTICAL_RUL_UNAVAILABLE: Fleet censored lifecycle records missing. Displaying condition-based trend projection only.`
