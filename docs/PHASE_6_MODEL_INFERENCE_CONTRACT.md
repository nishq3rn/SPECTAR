# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Model Inference Service, Input Validation & FastAPI Gateway Contracts
**Document ID:** `SPEC-DOC-079`  
**Classification:** Software Interface & Backend Integration Specification  
**Subsystem:** Machine Learning / Inference Gateway (`ml/inference/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Architecture

The **SPECTAR Model Inference Service** (`ml/inference/prediction_service.py`) provides the production runtime interface connecting trained machine-learning models to the FastAPI backend gateway and real-time telemetry handlers.

The service decouples frontend HTTP/WebSocket handlers from internal machine learning details:
- **No Direct File Access:** The backend never inspects or loads `.joblib` files from the filesystem.
- **Strict Input Validation:** Every incoming telemetry dictionary passes through `InputValidator` before reaching any model.
- **Graceful Error Recovery:** Missing channels, out-of-bounds readings, or unsupported domains return structured diagnostic responses rather than unhandled $500$ HTTP exceptions.

```
+----------------------------------------------------------------------------------------------------+
|                               SPECTAR BACKEND INFERENCE INTEGRATION FLOW                           |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  FastAPI Backend Gateway (backend/app/api/v1/endpoints/...)                                        |
|  POST /api/v1/inference/{task_id}                                                                  |
|              |                                                                                     |
|              v (Telemetry Payload: JSON dictionary)                                                |
|  +----------------------------------------------------------------------------------------------+  |
|  | PREDICTION SERVICE (ml.inference.prediction_service.PredictionService)                        |  |
|  +----------------------------------------------------------------------------------------------+  |
|              |                                                                                     |
|              v                                                                                     |
|  +----------------------------------------------------------------------------------------------+  |
|  | INPUT VALIDATION & DOMAIN FIREWALL (InputValidator)                                         |  |
|  | - Validates required features, types, non-NaN/Inf, valid numerical ranges                     |  |
|  | - Verifies domain compatibility against Austro AE330 aero-piston whitelist                   |  |
|  +----------------------------------------------------------------------------------------------+  |
|              |                                                                                     |
|              v (Validated pandas DataFrame row)                                                    |
|  +----------------------------------------------------------------------------------------------+  |
|  | MODEL REGISTRY LOOKUP & ARTIFACT INGESTION (ModelRegistry)                                    |  |
|  | - Dispatches to active VALIDATED model for target task_id                                    |  |
|  +----------------------------------------------------------------------------------------------+  |
|              |                                                                                     |
|              v                                                                                     |
|  +----------------------------------------------------------------------------------------------+  |
|  | INFERENCE, EXPLAINABILITY & CONFIDENCE EVALUATION                                            |  |
|  | - Generates class probabilities or anomaly score                                              |  |
|  | - Evaluates confidence tier and out-of-domain flag                                            |  |
|  | - Synthesizes natural engineering explanation text                                            |  |
|  +----------------------------------------------------------------------------------------------+  |
|              |                                                                                     |
|              v                                                                                     |
|  [ Standardized PredictionOutput Contract ]                                                        |
|  (prediction_id, task, model_id, prediction, scores, confidence_status, explanation, limitations)  |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Standardized JSON Output Contract

The API endpoint serializes the `PredictionOutput` dataclass into the following JSON response:

```json
{
  "prediction_id": "PRED_ANOM_20261117_002814_812",
  "task": "FAULT_CLASSIFICATION",
  "model_id": "SPECTAR_FAULT_RANDOM_FOREST_V1.0",
  "model_version": "1.0.0",
  "timestamp": 1794875294.812,
  "dataset_domain": "AERO_PISTON",
  "prediction": "INTAKE_RESTRICTION",
  "scores": {
    "NOMINAL": 0.021,
    "INTAKE_RESTRICTION": 0.945,
    "INJECTOR_COKING": 0.012,
    "RADIATOR_FOULING": 0.008,
    "OIL_PRESSURE_LOSS": 0.004,
    "PROPELLER_GOVERNOR_HUNTING": 0.006,
    "SENSOR_MEASUREMENT_FAULT": 0.004
  },
  "anomaly_score": null,
  "confidence_status": "HIGH",
  "input_quality_status": "PRISTINE",
  "out_of_domain": false,
  "contributing_features": [
    {"feature": "boost_ratio", "observed": 1.15, "unit": "bar/bar"},
    {"feature": "manifold_pressure_bar", "observed": 1.16, "unit": "bar"},
    {"feature": "throttle_pct", "observed": 82.0, "unit": "%"}
  ],
  "explanation": "Classified as INTAKE_RESTRICTION (Confidence: 94.5%): Manifold pressure / boost ratio index exhibits abnormal depression (boost_ratio = 1.15) relative to expected throttle demand.",
  "limitations": "Model trained on calibrated Austro AE330 MVEM simulation; valid for EASA-certified aero-piston diesel engines."
}
```

---

### 3. Graceful Failure Scenarios

1. **Missing Features:** If non-critical features are missing, `InputValidator` fills them with learned baseline nominals and flags `input_quality_status = "IMPUTED"`.
2. **Missing Essential Features:** If primary channels (`RPM`, `MAP`, `Oil Pressure`) are absent, the service immediately returns `input_quality_status = "DEGRADED"` and sets `prediction = None`.
3. **Out of Domain:** If incoming data originates from an unwhitelisted domain, the service returns `out_of_domain = True`, sets `confidence_status = "UNCALIBRATED"`, and appends an explicit advisory note.
