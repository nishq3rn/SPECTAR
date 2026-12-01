# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Frontend UI Integration Contract, Diagnostic Panels & Data Binding
**Document ID:** `SPEC-DOC-139`  
**Classification:** Frontend Systems Architecture & UI Data Binding Specification  
**Subsystem:** Frontend UI (`frontend/src/`) / Diagnostics  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. UI Integration Principles

In compliance with Project SPECTAR development rules:
- **No Unsolicited UI Redesign:** Phase 9 does not arbitrarily alter or break the existing frontend React application.
- **Contract-Based Data Binding:** Phase 9 provides typed TypeScript data structures and contract-compliant JSON endpoints to enable seamless frontend rendering of diagnostic metrics.

---

### 2. Frontend Diagnostic Component Mapping

```
+----------------------------------------------------------------------------------------------------+
|                                    PROJECT SPECTAR OPERATOR DASHBOARD                              |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ TOP BANNER: ENGINE HEALTH INDEX GAUGE ]                                                         |
|  - Radial Meter: EHI (0 - 100) with color gradient (Green: 85-100, Amber: 55-84, Red: 0-54)        |
|  - Uncertainty Band Ribbon: Bounded interval [lower_bound, upper_bound]                             |
|  - Trend Vector: Degradation rate arrow (d(EHI)/dt pts/min)                                        |
|                                                                                                    |
|  [ LEFT PANE: SUBSYSTEM STATUS CARDS ]                                                             |
|  - Lubrication: Oil Delivery Ratio (bar/kRPM), Oil Temp margin, Subsystem Score (0-100)            |
|  - Cooling: Coolant Temp, CHT Gradient, Radiator Heat Balance, Subsystem Score                    |
|  - Induction: Boost Ratio, Manifold Pressure vs Expected, Subsystem Score                          |
|  - Fuel Delivery: Rail Pressure, BSFC Discrepancy, Fuel Flow Residual, Subsystem Score              |
|  - Mechanical: Rotational Speed CV %, Vibration Power, Subsystem Score                             |
|                                                                                                    |
|  [ CENTER PANE: ACTIVE FAULT HYPOTHESES & EVIDENCE TIMELINE ]                                      |
|  - Hypothesis Cards: Fault Name, Subsystem, State (SUSPECTED / EVALUATING / CONFIRMED)             |
|  - Confidence Meter: Calibrated multi-source posterior belief (e.g. 92.4%)                         |
|  - Evidence Attribution Accordion: Expandable supporting vs conflicting sensor & model evidence    |
|                                                                                                    |
|  [ RIGHT PANE: ALERT MANAGER & POH EMERGENCY ACTIONS ]                                             |
|  - Alert Notification Stream: INFO, ADVISORY, CAUTION, WARNING, EMERGENCY                          |
|  - One-Click Operator Acknowledgment button                                                        |
|  - Pilot Operating Handbook (POH) Action Checklist (e.g. "Select electric aux fuel pump ON")       |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. TypeScript Interface Definition

```typescript
export interface SubsystemHealthScore {
  subsystem: string;
  score: number;
  status: 'NORMAL' | 'ADVISORY' | 'DEGRADED' | 'ANOMALOUS' | 'CRITICAL';
  degrading_factors: string[];
}

export interface EngineHealthAssessment {
  assessment_id: string;
  engine_id: string;
  timestamp: number;
  health_index: number;
  overall_state: 'NORMAL' | 'ADVISORY' | 'DEGRADED' | 'ANOMALOUS' | 'CRITICAL';
  uncertainty_bounds: {
    lower_bound: number;
    upper_bound: number;
    margin_ehi: number;
    epistemic: number;
    aleatoric: number;
  };
  subsystem_scores: Record<string, SubsystemHealthScore>;
  active_hypotheses: FaultHypothesis[];
  degradation_velocity_per_min: number;
  diagnostic_summary: string;
  recommended_action: string;
}
```

---

### 4. Verification

Frontend contract tests are executed via `node frontend/tests/test_frontend_contracts.mjs`, ensuring zero schema drift across releases.
