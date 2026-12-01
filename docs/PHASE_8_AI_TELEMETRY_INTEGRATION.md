# PROJECT SPECTAR — SPEC-DOC-112
## AI Model Integration, Streaming Feature Windows and Inference Dispatching
**Document ID:** SPEC-DOC-112  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Machine Learning & Streaming Inference Architecture  
**Author:** Applied AI Scientist & ML Engineering Lead

---

### 1. Executive Summary

In Project SPECTAR, AI models do not run in an isolated batch script. They operate as continuous diagnostic observers driven by streaming telemetry features. 

`SPEC-DOC-112` specifies the AI integration layer connecting streaming observations to the Phase 6 `PredictionService` ([ml/inference/prediction_service.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/ml/inference/prediction_service.py)).

Implemented modules:
- [telemetry/ai_integration/feature_trigger.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ai_integration/feature_trigger.py): Sliding temporal window buffer and statistical feature extractor.
- [telemetry/ai_integration/inference_dispatcher.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ai_integration/inference_dispatcher.py): Model routing and asynchronous inference execution.
- [telemetry/ai_integration/prediction_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ai_integration/prediction_validator.py): Prediction structure and contract verification.

---

### 2. Streaming Feature Windowing Architecture

Machine learning models require time-series features (rolling averages, variance, and rates of change) rather than instantaneous point samples.

The `FeatureTrigger` manages an in-memory sliding buffer of $W = 15$ frames:
1. **Window Fill:** Incoming normalized observations are appended to the buffer.
2. **Readiness Evaluation:** Once the buffer reaches capacity ($N \ge W$), `is_ready()` transitions to `True`.
3. **Feature Synthesis:** For each active channel $y_i$, the following features are synthesized:
   - Rolling mean: $\mu_i = \frac{1}{W} \sum_{k=1}^W y_{i, k}$
   - Rolling standard deviation: $\sigma_i = \sqrt{\frac{1}{W} \sum_{k=1}^W (y_{i, k} - \mu_i)^2}$
   - Rolling range: $\Delta y_i = \max(y_i) - \min(y_i)$
   - Rate of change: $\dot{y}_i = \frac{y_{i, \text{latest}} - y_{i, \text{oldest}}}{t_{\text{latest}} - t_{\text{oldest}}}$
   - Instantaneous value: $y_{i, \text{latest}}$

---

### 3. Model Dispatching and Task Routing

The `InferenceDispatcher` routes synthesized feature vectors to the appropriate Phase 6 diagnostic models:

| Diagnostic Task | Supported Models | Input Features | Dispatch Trigger |
| :--- | :--- | :--- | :--- |
| **`ANOMALY_DETECTION`** | Isolation Forest, Bottleneck Autoencoder | All rolling means, stds, and rates of change | Every 10 frames ($1.0\,\text{s}$). |
| **`FAULT_CLASSIFICATION`**| LightGBM, Random Forest, MLP | Multi-sensor thermodynamic features | Triggered when anomaly score exceeds threshold. |
| **`SENSOR_DIAGNOSTICS`** | Physics-Rule Engine, Sensor Random Forest | Channel residuals and plausibility bounds | Evaluated on every incoming frame. |

---

### 4. Prediction Validation and Safety Guardrails

All outputs from `PredictionService` are audited by `PredictionValidator` before being returned to users or stored in the database:
- Mandatory fields (`prediction_id`, `task`, `model_id`, `timestamp`) must be present.
- Confidence scores must be valid probabilities ($0.0 \le p \le 1.0$).
- Predictions contradicting fundamental physical constraints are flagged as suspect, preventing spurious automated emergency declarations.
