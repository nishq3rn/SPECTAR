# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Model Confidence, Uncertainty Quantification & Out-of-Domain Detection
**Document ID:** `SPEC-DOC-077`  
**Classification:** Model Reliability & Uncertainty Governance Specification  
**Subsystem:** Machine Learning / Inference Governance (`ml/inference/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Necessity of Knowing When the Model Does Not Know

In autonomous aerospace systems, an algorithm that generates confident false predictions when presented with corrupted data, unprecedented flight envelopes, or out-of-domain powerplants is a major flight safety hazard.

SPECTAR mandates an explicit **Prediction Confidence & Out-of-Domain Detection Protocol**:
- The model must never pretend to know the answer when presented with implausible or foreign measurements.
- Every inference response must explicitly declare its operational validity state, uncertainty tier, and known limitations.

```
+----------------------------------------------------------------------------------------------------+
|                             PREDICTION CONFIDENCE & UNCERTAINTY CONTRACT                           |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  Incoming Telemetry Payload                                                                        |
|              |                                                                                     |
|              v                                                                                     |
|  1. INGESTION SANITY GATE                                                                          |
|     - Are required primary channels present? (RPM, MAP, Fuel Flow, Oil Pressure)                   |
|     - Is NaN / missing percentage > 20%?                                                           |
|     [ If FAIL -> Return State: "INSUFFICIENT_INPUT_DATA", Prediction = NULL ]                       |
|              |                                                                                     |
|              v                                                                                     |
|  2. DOMAIN ENVELOPE GATE (AERO-PISTON WHITELIST)                                                   |
|     - Is engine RPM in [400, 4500]? Manifold pressure in [0.2, 3.5] bar?                           |
|     - Does dataset identifier match compatible aero whitelist?                                     |
|     [ If FAIL -> Return State: "OUT_OF_DOMAIN", Confidence = "UNCALIBRATED" ]                      |
|              |                                                                                     |
|              v                                                                                     |
|  3. MODEL INFERENCE & CONFIDENCE ESTIMATION                                                        |
|     - Maximum softmax / tree probability P_max = max(p_1, ..., p_K)                                |
|     - Entropy of predicted distribution H(p) = - sum(p_k * log(p_k))                               |
|                                                                                                    |
|     Confidence Tiers:                                                                              |
|     * P_max >= 0.75 and H(p) < 0.6  -> Status: "HIGH"                                              |
|     * 0.50 <= P_max < 0.75          -> Status: "MEDIUM"                                            |
|     * P_max < 0.50 or H(p) >= 1.2   -> Status: "LOW" (Flagged for Operator Review)                 |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Standardized Prediction Quality States

Every prediction returned by `PredictionService` conforms to one of six mutually exclusive system states:

| System State Code | Meaning | Downstream Avionics Action |
| :--- | :--- | :--- |
| `VALID_PREDICTION` | Telemetry is within certified aero-piston envelope; confidence $\ge 0.75$. | Safe for automated cockpit display and advisory dispatch. |
| `LOW_CONFIDENCE` | Model prediction probability is dispersed ($< 0.50$); near decision boundary. | Flag advisory as "UNCONFIRMED — MONITOR SENSOR ENVELOPE". |
| `INSUFFICIENT_INPUT_DATA` | Essential sensor channels are missing or unrecoverable. | Declare sensor telemetry degraded; request bus retransmission. |
| `OUT_OF_DOMAIN` | Telemetry originates from an incompatible domain (marine, turbofan, electric). | Refuse prediction; log domain mismatch error. |
| `UNSUPPORTED_TASK` | Requested capability cannot be supported on the input data source. | Return explicit unsupported notice; zero fabricated outputs. |
| `MODEL_UNAVAILABLE` | Target model artifact is unvalidated, corrupted, or not loaded. | Trigger fallback rule-based diagnostic engine. |

---

### 3. Verification & Governance Integration

This contract is enforced directly in `ml/inference/input_validator.py` and `ml/inference/prediction_service.py`. If an operator attempts to run an Austro AE330 diagnostic model against marine diesel or electric UAV data, the service returns `out_of_domain = True` with an explicit explanation, safeguarding mission safety.
