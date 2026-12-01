# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Alert Lifecycle, Criticality Grading & Event Deduplication
**Document ID:** `SPEC-DOC-136`  
**Classification:** Operational Safety & Alert Management Specification  
**Subsystem:** Diagnostic Layer / Alerts (`diagnostics/alerts/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Alert Lifecycle Architecture

Diagnostic alerts notify flight crews, autonomous mission planners, and maintenance teams of actionable changes in engine health.
To prevent alert fatigue and redundant notifications, Project SPECTAR implements a five-state lifecycle:

```
          [ Hypothesis Trigger ]
                     │
                     ▼
             ┌───────────────┐
             │    RAISED     │
             └───────┬───────┘
                     ├────────────────────────┐
                     │ (Operator Acknowledges)│ (Severity increases)
                     ▼                        ▼
             ┌───────────────┐        ┌───────────────┐
             │ ACKNOWLEDGED  │        │   ESCALATED   │
             └───────┬───────┘        └───────┬───────┘
                     │                        │
                     └───────────┬────────────┘
                                 │ (Hypothesis Cleared / Dismissed)
                                 ▼
                         ┌───────────────┐
                         │   RESOLVED    │
                         └───────────────┘
```

---

### 2. Operational Criticality Hierarchy

Alert severities adhere to aerospace cockpit standards (DO-178C / CS-E):

| Severity Level | Color Coding | Cockpit Aural Cue | Operational Action Required |
| :--- | :--- | :--- | :--- |
| `INFO` | Blue | None | Routine status update; logged to telemetry archive. |
| `ADVISORY` | Cyan | Single Chime | Inconsequential residual drift or single sensor noise. Monitor trends. |
| `CAUTION` | Amber | Repeating Chime | Degrading subsystem margin. Immediate attention required; plan alternate. |
| `WARNING` | Red | Continuous Bell | Significant degradation or safety threat. Execute POH emergency checklist. |
| `EMERGENCY` | Flashing Red | Master Caution Siren | Catastrophic failure imminent (e.g. oil loss). Immediate forced landing. |

---

### 3. Deduplication & Cross-Phase Event Routing

- **Deduplication:** The `AlertManager` in [diagnostics/alerts/alert_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/alerts/alert_manager.py) maps open alerts by `fault_code`. Re-evaluating an existing hypothesis updates the active alert's confidence and timestamp rather than generating redundant duplicates.
- **Phase 8 Integration:** Whenever a new alert is `RAISED` or `ESCALATED`, it is forwarded to the telemetry `EventManager` ([telemetry/events/event_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/events/event_manager.py)) to ensure unified system-wide event broadcasting.

---

### 4. Implementation Reference

- Lifecycle Data Model: [diagnostics/alerts/event_lifecycle.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/alerts/event_lifecycle.py)
- Severity Engine: [diagnostics/alerts/severity_engine.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/alerts/severity_engine.py)
- Alert Manager: [diagnostics/alerts/alert_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/alerts/alert_manager.py)
