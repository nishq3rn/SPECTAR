# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Fault Hypothesis Lifecycle Engine, State Machine & Validation Gates
**Document ID:** `SPEC-DOC-130`  
**Classification:** Diagnostic State Machines & Decision Governance  
**Subsystem:** Diagnostic Layer / Hypotheses (`diagnostics/hypotheses/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Conceptual Framework

In critical aerospace systems, a diagnosis is not a momentary boolean spike. It is an evolving stateful hypothesis that requires ongoing corroboration before triggering operational contingencies or flight aborts.

The Project SPECTAR Fault Hypothesis Engine manages candidate fault modes through a rigorous finite state machine (FSM).

---

### 2. Hypothesis State Transition Diagram

```
                 [ Incoming Fused Evidence ]
                              │
                              ▼ (Confidence >= 0.35)
                      ┌───────────────┐
                      │   SUSPECTED   │ ◄───────────────────────────┐
                      └───────┬───────┘                             │
                              │ (Confidence >= 0.55                 │ (Confidence drops
                              │  & Frames >= 2)                     │  to 0.35 - 0.54)
                              ▼                                     │
                      ┌───────────────┐                             │
                      │  EVALUATING   │ ────────────────────────────┘
                      └───────┬───────┘
                              │ (Confidence >= 0.85
                              │  & Frames >= 3
                              │  & Conflict <= 0.20)
                              ▼
               ┌─────────────────────────────┐
               │    CONFIRMED_BY_EVIDENCE    │
               └──────────────┬──────────────┘
                              │ (Verified by teardown / ground truth)
                              ▼
               ┌─────────────────────────────┐
               │  CONFIRMED_BY_GROUND_TRUTH  │
               └─────────────────────────────┘

    (From ANY State when Confidence < 0.25 OR Conflict Dominates)
                              │
                              ▼
                      ┌───────────────┐
                      │   DISMISSED   │ (Moved to History / Cleared)
                      └───────────────┘
```

---

### 3. Transition Rules & Mathematical Thresholds

| Source State | Target State | Trigger Conditions |
| :--- | :--- | :--- |
| `None` | `SUSPECTED` | Initial fused belief $c \ge 0.35$. Creates `FaultHypothesis`. |
| `SUSPECTED` | `EVALUATING` | Fused belief $c \ge 0.55$ and consecutive frames active $k \ge 2$. |
| `EVALUATING` | `CONFIRMED_BY_EVIDENCE` | Multi-source convergence $c \ge 0.85$, $k \ge 3$, conflicting items $\le 0.20 \times \text{supporting}$. |
| `ANY` | `CONFIRMED_BY_GROUND_TRUTH`| Explicit ground truth verification flag provided (e.g. simulation holdout annotation). |
| `ANY` | `DISMISSED` | Fused belief drops below $c < 0.25$, or conflicting evidence count exceeds $2 \times \text{supporting}$. |

---

### 4. Implementation Reference

- Data Model: [diagnostics/hypotheses/fault_hypothesis.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/hypotheses/fault_hypothesis.py)
- Transition Validator: [diagnostics/hypotheses/hypothesis_validation.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/hypotheses/hypothesis_validation.py)
- Stateful Manager: [diagnostics/hypotheses/hypothesis_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/hypotheses/hypothesis_manager.py)
