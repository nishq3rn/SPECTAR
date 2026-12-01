# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Diagnostic & Health Monitoring Architecture, Evidence Fusion Pipeline & Subsystem Interfaces
**Document ID:** `SPEC-DOC-123`  
**Classification:** Systems Architecture & Signal Processing Specification  
**Subsystem:** Diagnostic Layer Core Architecture (`diagnostics/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Architectural Philosophy: The Evidence-Driven Triad

Project SPECTAR implements a **Triad Architecture** for diagnostic decision-making that rejects single-point threshold trips or black-box model outputs:

$$\text{Diagnostic Assessment} = \mathcal{F}_{\text{Fusion}}\Big(\mathcal{Q}_{\text{Sensor}},\, \mathcal{R}_{\text{Physics}},\, \mathcal{M}_{\text{AI}},\, \mathcal{T}_{\text{Temporal}}\Big)$$

Where:
1. $\mathcal{Q}_{\text{Sensor}}$: **Sensor Quality Gate** (Phase 8). Flags noisy, stuck, or out-of-bounds transducers. If a channel fails quality checks, it is disqualified from generating engine mechanical fault diagnoses.
2. $\mathcal{R}_{\text{Physics}}$: **Physics Residual Observer** (Phase 7). Computes continuous discrepancies $r_i = y_{\text{obs}, i} - y_{\text{exp}, i}$ and normalized distances $z_i = r_i / \sigma_i$ relative to certified engine thermodynamic baselines.
3. $\mathcal{M}_{\text{AI}}$: **Machine Learning Models** (Phase 6). Evaluates complex, non-linear multi-variable interactions via trained anomaly detectors and fault classification ensembles.
4. $\mathcal{T}_{\text{Temporal}}$: **Temporal Logic & Trend Engine**. Filters transients using frame persistence, dual-threshold hysteresis, and degradation velocity tracking ($d(EHI)/dt$).

---

### 2. Multi-Stage Pipeline Execution Flow

```
[ Incoming Telemetry Frame (Phase 8) ]
                  │
                  ▼
[ STAGE 1: Sensor Quality Gating ] ──── Channel Degraded? ───► [ Post FAULT_SENSOR_* ]
                  │ (Healthy channels only)                      [ Quarantine Channel ]
                  ▼
[ STAGE 2: Physics Residual Evaluation ]
  - Compute observed vs digital twin expected states
  - Form normalized z-score vector
                  │
                  ▼
[ STAGE 3: AI Inference Evaluation ]
  - Dispatch to PredictionService (Anomaly Detector + Fault Classifier)
  - Generate class probability vector and confidence scores
                  │
                  ▼
[ STAGE 4: Evidence Collection & Provenance Tagging ]
  - Structure into DiagnosticEvidenceItem with source ID, polarity, confidence
  - Tag provenance lineage (sensors, timestamps, model IDs, equations)
                  │
                  ▼
[ STAGE 5: Multi-Source Evidence Fusion ]
  - Apply correlation management (discount redundant evidence)
  - Execute Evidential Reasoning / Bayesian Combination
  - Calculate Epistemic & Aleatoric Uncertainty
                  │
                  ▼
[ STAGE 6: Fault Hypothesis Lifecycle Manager ]
  - Match evidence patterns against Verified Fault Taxonomy
  - Update hypothesis state: SUSPECTED ──► EVALUATING ──► CONFIRMED_BY_EVIDENCE
  - Apply persistence time & dual-threshold hysteresis
                  │
                  ▼
[ STAGE 7: Engine Health Index (EHI) & Subsystem Scoring ]
  - Aggregate subsystem scores (Lubrication, Cooling, Fuel, Mechanical, Instrumentation)
  - Calculate global EHI (0 - 100) and track degradation rate d(EHI)/dt
                  │
                  ▼
[ STAGE 8: Explainability & Alert Management ]
  - Generate human-readable evidence summaries and operational recommendations
  - Publish structured alerts (INFO, ADVISORY, CAUTION, WARNING, EMERGENCY)
  - Persist to database (health_assessments, diagnostic_hypotheses)
```

---

### 3. Subsystem Modularity

The `diagnostics/` codebase is partitioned into self-contained, testable sub-packages:
- `diagnostics.taxonomy`: Central fault registry and capability definitions.
- `diagnostics.evidence`: Evidence schemas, collection routines, validation gating, and provenance tracking.
- `diagnostics.fusion`: Evidential reasoning, Bayesian updating, and correlation matrices.
- `diagnostics.hypotheses`: Fault hypothesis state machines, lifecycle management, and validation.
- `diagnostics.temporal`: Time persistence filters, hysteresis, trend regression, and operational phase correlation.
- `diagnostics.health`: Engine Health Index (EHI), subsystem scoring, and uncertainty quantification.
- `diagnostics.explanations`: Natural language rationale generation and evidence attribution summaries.
- `diagnostics.alerts`: Criticality assessment, alert deduplication, and event lifecycle tracking.
- `diagnostics.history`: In-memory time series buffers and SQLite database persistence.
- `diagnostics.services`: Orchestrating services (`DiagnosticService`, `HealthService`).

---

### 4. Safety & Verification Standards

In alignment with FAA DO-178C and EASA CS-E guidelines:
- No unhandled exceptions can crash the diagnostic pipeline; graceful degradation is enforced.
- Missing channels trigger explicit uncertainty penalties rather than null pointer errors.
- Every assessment retains full cryptographic / traceability references back to the raw telemetry message ID.
