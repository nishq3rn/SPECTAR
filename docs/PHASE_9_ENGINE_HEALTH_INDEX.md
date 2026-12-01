# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Engine Health Index (EHI): Subsystem Weighting & Scoring Formulation
**Document ID:** `SPEC-DOC-132`  
**Classification:** Quantitative Health Metrics & Subsystem Aggregation  
**Subsystem:** Diagnostic Layer / Health Assessment (`diagnostics/health/health_index.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Conceptual Definition of Engine Health Index (EHI)

The Engine Health Index (EHI) is a composite quantitative metric ranging from $0.0$ (complete mechanical/thermal failure) to $100.0$ (flawless factory nominal baseline).
Unlike arbitrary scalar indicators, EHI is built from a bottom-up aggregation of five critical aero-piston subsystems:

$$EHI = \sum_{j \in \text{Subsystems}} W_j \cdot S_j$$

Subject to $\sum W_j = 1.0$.

---

### 2. Subsystem Weighting & Criticality Allocation

The weights reflect the catastrophic risk associated with subsystem loss during UAV flight:

| Subsystem | Weight $W_j$ | Critical Justification |
| :--- | :--- | :--- |
| **Lubrication** | $0.30$ | Hydrodynamic bearing film collapse leads to journal seizure in $< 60$ seconds. Highest single hazard. |
| **Cooling** | $0.25$ | Liquid coolant loss causes cylinder head thermal runaway and piston crown melting. |
| **Fuel Delivery** | $0.20$ | Common-rail pressure drop causes flameout / uncommanded engine shutdown. |
| **Induction & Boost**| $0.10$ | Turbocharger wastegate failure causes boost loss or structural overboost. |
| **Mechanical / Governor** | $0.10$ | Propeller pitch governor hunting causes thrust oscillations and aerodynamic buffeting. |
| **Instrumentation** | $0.05$ | Loss of sensor fidelity degrades monitoring capability but does not immediately kill the physical engine. |

---

### 3. Subsystem Health Scoring Formula

Each subsystem score $S_j \in [0, 100]$ begins at $100.0$ and is penalized by active hypotheses, normalized residual deviations, and degraded sensor channels:

$$S_j = \max\left(0,\, 100.0 - \sum \text{Penalty}_{\text{hyp}} - \sum \text{Penalty}_{z} - \sum \text{Penalty}_{\text{sensor}}\right)$$

Where:
- $\text{Penalty}_{\text{hyp}} = \text{SeverityMultiplier} \times \text{StateMultiplier} \times \text{Confidence}$
- $\text{Penalty}_{z} = \max(0,\, (|z| - 2.0) \times 3.5)$
- $\text{Penalty}_{\text{sensor}} = 20.0$ per failed channel in that subsystem.

#### Hard Safety Ceiling
If the **Lubrication Subsystem** drops below $40.0$ ($S_{\text{lub}} < 40$), the global composite EHI is capped at $39.0$ regardless of other subsystem health scores, enforcing an emergency operational classification.

---

### 4. Implementation Reference

Implemented in [diagnostics/health/health_index.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/health/health_index.py) via `HealthIndexCalculator`.
