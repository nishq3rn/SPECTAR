# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Diagnostic Confidence & Epistemic Uncertainty Quantification
**Document ID:** `SPEC-DOC-134`  
**Classification:** Statistical Confidence & Uncertainty Quantification  
**Subsystem:** Diagnostic Layer / Uncertainty (`diagnostics/health/health_uncertainty.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Aleatoric vs. Epistemic Uncertainty Decomposition

A robust aerospace diagnostic system must communicate not only its best estimate of engine health, but also how certain it is of that estimate.
Project SPECTAR partitions diagnostic uncertainty into two rigorous components:

$$\text{Total Uncertainty} = \mathcal{U}_{\text{epistemic}} + \mathcal{U}_{\text{aleatoric}}$$

1. **Aleatoric Uncertainty ($\mathcal{U}_{\text{aleatoric}}$):** Inherent, irreducible stochastic noise in sensor telemetry, aerodynamic vibration, and electromagnetic interference.
2. **Epistemic Uncertainty ($\mathcal{U}_{\text{epistemic}}$):** Uncertainty arising from incomplete knowledge, missing telemetry channels, uncalibrated flight regimes, or domain mismatch (e.g. evaluating models on non-aero datasets).

---

### 2. Uncertainty Quantification Model

The `HealthUncertaintyEngine` computes:

$$\mathcal{U}_{\text{epistemic}} = \min\left(0.60,\, \sum_{s \in \text{MissingCritical}} 0.12 + \sum_{s \in \text{Degraded}} 0.08 + \mathcal{P}_{\text{domain}}\right)$$

Where $\mathcal{P}_{\text{domain}} = 0.35$ if the data source is uncertified cross-domain (automotive or marine), and $0.05$ if synthetic.

$$\mathcal{U}_{\text{aleatoric}} = \min\left(0.30,\, \sigma_{\text{sensor\_noise}} + 0.08 \cdot \mathbb{I}_{\text{transient}}\right)$$

Composite uncertainty margin on Engine Health Index (in points):

$$\text{Margin}_{\text{EHI}} = \Big(0.70 \cdot \mathcal{U}_{\text{epistemic}} + 0.30 \cdot \mathcal{U}_{\text{aleatoric}}\Big) \times 25.0$$

---

### 3. Asymmetric Confidence Intervals

Rather than reporting a point health score, the system publishes bounded intervals:

$$EHI_{\text{bounded}} = \Big[\max(0.0,\, EHI - \text{Margin}),\, \min(100.0,\, EHI + \text{Margin})\Big]$$

When critical sensors drop out, the health score may appear moderately degraded, but the confidence bounds expand significantly (e.g. $[45.0, 85.0]$), signaling to autonomous mission planners that the engine state is partially unobservable.

---

### 4. Implementation Reference

Implemented in [diagnostics/health/health_uncertainty.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/health/health_uncertainty.py).
