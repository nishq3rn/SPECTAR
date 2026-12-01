# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Supervised Fault Classifier Integration & Class Probability Mapping
**Document ID:** `SPEC-DOC-128`  
**Classification:** Supervised Machine Learning & Multi-Class Inference Integration  
**Subsystem:** Diagnostic Layer / ML Integration (`diagnostics/evidence/evidence_collector.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Model Registry Handshake

Phase 6 established trained multi-class classifiers (`RandomForest`, `GradientBoosting`, `MLP`) registered in the Model Registry.
Phase 9 integrates these models via the unified `PredictionService` interface:

```python
pred_output = prediction_service.predict(
    task_id="FAULT_CLASSIFICATION",
    telemetry=feature_dict,
    domain="AERO_PISTON",
)
```

The output yields:
- `predicted_class`: Specific fault class name (e.g. `OIL_PRESSURE_LOSS`, `INTAKE_RESTRICTION`).
- `confidence`: Softmax or ensemble probability $[0.0, 1.0]$.
- `probabilities`: Full probability distribution over all registered classes.
- `model_id` & `model_version`: Provenance tracking metadata.

---

### 2. Mapping Classes to the Verified Fault Taxonomy

To maintain strict taxonomy coherence, Phase 9 translates model class strings into certified fault codes:

| Phase 6 Classifier Class | Phase 9 Taxonomy Fault Code | Subsystem | Inherent Criticality |
| :--- | :--- | :--- | :--- |
| `NOMINAL` | *Baseline normal operation* | ALL | Baseline |
| `INTAKE_RESTRICTION` | `FAULT_INTAKE_RESTRICTION` | INDUCTION | CAUTION (3) |
| `INJECTOR_COKING` | `FAULT_INJECTOR_COKING` | FUEL | WARNING (3) |
| `RADIATOR_FOULING` | `FAULT_RAD_FOULING` | COOLING | WARNING (3) |
| `OIL_PRESSURE_LOSS` | `FAULT_OIL_PRESS_LOSS` | LUBRICATION | EMERGENCY (5) |
| `PROPELLER_GOVERNOR_HUNTING` | `FAULT_GOVERNOR_HUNTING` | MECHANICAL | CAUTION (2) |
| `SENSOR_MEASUREMENT_FAULT` | `FAULT_SENSOR_DRIFT` | INSTRUMENTATION | ADVISORY (2) |

---

### 3. Classification Evidence Weighting & Safeguards

- **Weight Assignment:** Classified predictions receive a fusion weight of $w = 0.25$.
- **Never a Sole Confirmer:** In strict adherence to aerospace safety requirements, an AI classifier prediction alone **never** confirms a diagnosis without corroboration from physical residuals ($r_i$) or sensor quality gates.
- **Cross-Domain Penalty:** If inference is executed on non-aero-piston datasets (e.g. automotive or marine diesel), confidence is automatically discounted by $65\%$, and flagged in audit logs.

---

### 4. Implementation Reference

The ingestion and mapping logic is implemented in [diagnostics/evidence/evidence_collector.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/diagnostics/evidence/evidence_collector.py).
