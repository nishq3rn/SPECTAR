# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Mission Assessment State Machine
**Document ID:** `SPEC-DOC-154`  
**Classification:** Software Architecture & Safety State Machine  
**Subsystem:** Mission Reliability (`mission_reliability/assessment/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. State Machine Philosophy

The mission assessment system must behave deterministically. It must never jump into unvalidated states, must clearly articulate reasons for degraded confidence, and must NEVER claim "Mission Safe" or authorize flight clearance.

### 2. State Definitions

The `MissionAssessmentState` enum defines seven discrete states:
1. `ASSESSMENT_UNAVAILABLE`: System initialized but no telemetry or engine profile loaded.
2. `CONFIGURATION_INCOMPLETE`: Profile lacks required structural segments or parameters.
3. `ASSESSMENT_IN_PROGRESS`: Telemetry actively being integrated across profile segments.
4. `ASSESSMENT_AVAILABLE`: Complete telemetry, valid sensors, low uncertainty ($U \le 0.40$), all segments evaluated.
5. `ASSESSMENT_WITH_LIMITATIONS`: Moderate uncertainty ($0.40 < U \le 0.70$), missing optional airframe specs, or minor sensor anomalies; assessment valid but constrained.
6. `ELEVATED_CONCERN`: Severe physical constraint breached (e.g. oil pressure drop, coolant overtemp) or high composite risk score ($S_{\text{risk}} \ge 50.0$).
7. `INDETERMINATE`: Epistemic uncertainty exceeds safety threshold ($U > 0.70$) or critical sensors lost; state cannot be verified with sufficient confidence.

### 3. Transition Rules

```mermaid
stateDiagram-v2
    [*] --> ASSESSMENT_UNAVAILABLE
    ASSESSMENT_UNAVAILABLE --> CONFIGURATION_INCOMPLETE : Invalid Profile
    ASSESSMENT_UNAVAILABLE --> ASSESSMENT_IN_PROGRESS : Valid Profile Loaded
    CONFIGURATION_INCOMPLETE --> ASSESSMENT_IN_PROGRESS : Profile Corrected
    ASSESSMENT_IN_PROGRESS --> ASSESSMENT_AVAILABLE : High Confidence Assessment
    ASSESSMENT_IN_PROGRESS --> ASSESSMENT_WITH_LIMITATIONS : Moderate Uncertainty / Missing Spec
    ASSESSMENT_IN_PROGRESS --> ELEVATED_CONCERN : Severe Fault / Negative Margin
    ASSESSMENT_IN_PROGRESS --> INDETERMINATE : Critical Sensor Loss / High Uncertainty
    ASSESSMENT_AVAILABLE --> ELEVATED_CONCERN : Severe Degrade Detected
    ASSESSMENT_AVAILABLE --> INDETERMINATE : Telemetry Lost
    ASSESSMENT_WITH_LIMITATIONS --> ELEVATED_CONCERN : Hazard Escalates
    ELEVATED_CONCERN --> ASSESSMENT_AVAILABLE : Fault Cleared / Recovered
    INDETERMINATE --> ASSESSMENT_AVAILABLE : Telemetry Restored
```

### 4. Implementation References
- State Machine: [mission_state.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/assessment/mission_state.py)
- Assessor: [mission_assessor.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/assessment/mission_assessor.py)
