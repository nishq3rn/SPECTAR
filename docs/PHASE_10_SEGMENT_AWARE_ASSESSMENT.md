# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Segment-Aware Mission Feasibility Assessment
**Document ID:** `SPEC-DOC-145`  
**Classification:** Operational Systems Engineering  
**Subsystem:** Mission Reliability (`mission_reliability/assessment/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Purpose and Methodology

Flight operations do not experience constant stress across time; engine demand changes dramatically across flight segments. A degraded turbocharger wastegate may render high-altitude climb completely infeasible while still permitting extended loiter at moderate altitudes. 

The **Segment-Aware Assessment Engine** evaluates engine state not as an abstract score, but against the specific physical demands of each planned flight phase.

### 2. Segment-by-Segment Evaluation Matrix

For each flight segment $k \in \{1, \dots, N\}$, the assessment computes:
1. **Power Feasibility ($P_{\text{margin}, k}$):**
   $$P_{\text{avail}, k} = P_{\text{rated}}(z_k, T_{\text{amb}}) \times (1 - \delta_{\text{health}})$$
   $$P_{\text{margin}, k} = P_{\text{avail}, k} - P_{\text{req}, k}$$
   If $P_{\text{margin}, k} < 0$, the segment is flagged `POWER_DEFICIENT`.

2. **Thermal Envelope Margin ($\Delta T_{\text{cool}, k}$):**
   $$\Delta T_{\text{cool}, k} = T_{\text{limit, coolant}} - T_{\text{coolant, est}}(P_{\text{req}, k})$$
   Under known coolant leakage or sensor anomalies, if expected coolant temp exceeds 105°C, segment feasibility is downgraded.

3. **Criticality Gating:**
   - Low criticality segments (e.g. loiter) can tolerate minor power deficits by reducing station speed.
   - Critical segments (`TAKEOFF`, `APPROACH_LANDING`, initial `CLIMB`) require strictly positive power margins ($> 10\text{ kW}$) and intact primary oil/cooling channels.

### 3. Trajectory-Wide Feasibility Propagation

A mission is classified as:
- **FEASIBLE:** All segments satisfy power margins, thermal constraints, and fuel requirements.
- **MARGINAL / CONSTRAINED:** One or more non-critical segments have narrow margins (< 5 kW), or require operational workarounds (e.g. restricted max climb rate).
- **INFEASIBLE:** A critical segment has a negative power margin or active critical subsystem failure (e.g. loss of lubrication).

### 4. Implementation References
- Assessor: [mission_assessor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/assessment/mission_assessor.py)
- Performance Estimator: [performance_estimator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/performance/performance_estimator.py)
