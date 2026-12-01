# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## AI Anomaly Detection Model Integration & Out-of-Family Scoring
**Document ID:** `SPEC-DOC-127`  
**Classification:** Unsupervised Machine Learning & Novelty Detection Integration  
**Subsystem:** Diagnostic Layer / ML Integration (`diagnostics/evidence/evidence_collector.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Role of Unsupervised Anomaly Detection

While physics models calculate known thermodynamic relationships and supervised classifiers recognize known fault modes, unsupervised anomaly detection models (Phase 6: `SpectarIsolationForest`, `SpectarAutoencoder`, `SpectarRobustZScore`) identify **novel, unmodelled, or out-of-family operating patterns**.

In Phase 9, anomaly detection outputs are integrated not as standalone diagnoses, but as general exploratory evidence items:
- Target Fault: `GENERAL_ANOMALY`
- Source Type: `AI_ANOMALY_DETECTOR`
- Weight: $0.15$ (Conservative weighting to prevent false trips on non-standard mission maneuvers).

---

### 2. Anomaly Score Normalization & Evidence Calibration

Raw anomaly scores from disparate algorithms (e.g. Isolation Forest path length vs Autoencoder mean squared reconstruction error) are calibrated into continuous confidence metrics:

$$\text{Confidence}_{\text{anomaly}} = \frac{1}{1 + \exp\Big(-\alpha \cdot (s_{\text{anomaly}} - s_{\text{threshold}})\Big)}$$

Where:
- $s_{\text{anomaly}}$ is the normalized reconstruction or decision score.
- $s_{\text{threshold}}$ is the $99^{\text{th}}$ percentile nominal baseline cutoff.
- $\alpha$ is the calibration steepness parameter.

---

### 3. Cross-Subsystem Corroboration

An AI anomaly detection trip alone cannot advance a specific mechanical fault hypothesis to `CONFIRMED_BY_EVIDENCE`.
However:
1. It raises the overall engine vigilance state.
2. It increases the sampling frequency and diagnostic attention on related subsystems.
3. When combined with an emerging physics residual, it accelerates hypothesis escalation from `SUSPECTED` to `EVALUATING`.

---

### 4. Implementation Reference

The ingestion and mapping of anomaly detection predictions into `DiagnosticEvidenceItem` is implemented in [diagnostics/evidence/evidence_collector.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/evidence/evidence_collector.py) via `collect_from_ai_predictions()`.
