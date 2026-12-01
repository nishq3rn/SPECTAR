# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Modular AI Architecture, Model Hierarchy & Unified Inference Contracts
**Document ID:** `SPEC-DOC-067`  
**Classification:** Software Architecture & Applied Machine Learning Specification  
**Subsystem:** Machine Learning Subsystem (`ml/models/`, `ml/inference/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Design Principles

In aviation safety-critical environments, an AI architecture must be modular, auditable, and decoupled from frontend or database implementation details. Forcing disparate predictive tasks into a single monolithic multi-task neural network causes:
1. **Coupled Failures:** A failure in one task (e.g., RUL estimation under an uncalibrated operating state) corrupts discrete fault diagnosis.
2. **Opaque Governance:** Difficulty in validating, certifying, and replacing individual component models without retraining the entire system.
3. **Inflexible Deployment:** Anomaly detection may run at $10.0\,\text{Hz}$ in an edge avionics buffer, while RUL prognostics runs hourly or post-flight.

**PROJECT SPECTAR** implements a decoupled, modular AI architecture where each task family operates through an independent model pipeline conforming to a universal base contract:

```
+----------------------------------------------------------------------------------------------------+
|                                    SPECTAR MODULAR AI ARCHITECTURE                                 |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  MODEL-READY TELEMETRY (data/model_ready/ or live streaming buffer)                                |
|             |                                                                                      |
|             v                                                                                      |
|  [ INPUT VALIDATION & DOMAIN FIREWALL ] (InputValidator)                                           |
|  - Verifies feature count, expected column names, non-NaN/Inf, valid unit conversions              |
|  - Evaluates Domain Compatibility (Rejects marine diesel or electric UAV with Out-Of-Domain status) |
|             |                                                                                      |
|             v                                                                                      |
|  [ TASK ROUTER & MODEL ORCHESTRATOR ] (PredictionService)                                          |
|             |                                                                                      |
|             +-----------------------+-----------------------+-----------------------+              |
|             |                       |                       |                       |              |
|             v                       v                       v                       v              |
|    +-----------------+     +-----------------+     +-----------------+     +-----------------+     |
|    | TASK A: ANOMALY |     | TASK B: FAULT   |     | TASK C: SENSOR  |     | TASK E: RUL     |     |
|    | DETECTION       |     | CLASSIFICATION  |     | DISAMBIGUATION  |     | PROGNOSTICS     |     |
|    | - Stat Baseline |     | - Logistic Reg  |     | - Parity Check  |     | - Piecewise     |     |
|    | - Isol. Forest  |     | - Random Forest |     | - Dual Residual |     |   Linear        |     |
|    | - One-Class SVM |     | - Gradient Boost|     | - Origin Model  |     |   Regressor     |     |
|    | - Deep Vector AE|     | - MLP Neural    |     |                 |     |                 |     |
|    +-----------------+     +-----------------+     +-----------------+     +-----------------+     |
|             |                       |                       |                       |              |
|             +-----------------------+-----------------------+-----------------------+              |
|                                     |                                                              |
|                                     v                                                              |
|                     +-------------------------------+                                              |
|                     | TASK D: ENGINE-HEALTH         |                                              |
|                     | ASSESSMENT (CHI ENGINE)       |                                              |
|                     | - Residual Aggregation        |                                              |
|                     | - Certified Limit Margins     |                                              |
|                     +-------------------------------+                                              |
|                                     |                                                              |
|                                     v                                                              |
|                     +-------------------------------+                                              |
|                     | PREDICTION CONFIDENCE &       |                                              |
|                     | UNCERTAINTY ESTIMATOR         |                                              |
|                     +-------------------------------+                                              |
|                                     |                                                              |
|                                     v                                                              |
|                     +-------------------------------+                                              |
|                     | EXPLAINABILITY LAYER (XAI)    |                                              |
|                     | - Feature Attribution         |                                              |
|                     | - Engineering Explanations    |                                              |
|                     +-------------------------------+                                              |
|                                     |                                                              |
|                                     v                                                              |
|                     [ STANDARDIZED PREDICTION OUTPUT ]                                             |
|                     (PredictionOutput schema ready for FastAPI Backend)                            |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Core Object-Oriented Architecture (`ml/models/`)

#### 2.1 Abstract Base Class (`SpectarBaseModel`)
All models in SPECTAR inherit from `SpectarBaseModel` (`ml/models/base_model.py`), enforcing consistent signatures:
- `fit(X, y=None, groups=None)`: Fits the model using training data only, respecting group partitions.
- `predict(X)`: Generates primary predictions (class label, binary anomaly flag, or continuous RUL).
- `predict_proba(X)` or `decision_function(X)`: Produces uncalibrated continuous scores or probability distributions.
- `explain(X, sample_idx=0)`: Computes local feature attribution for the specified observation.
- `save(path)` & `load(path)`: Serializes and deserializes model artifacts with SHA-256 integrity verification.

#### 2.2 Standardized Output Contract (`PredictionOutput`)
Every inference call returns a strongly typed dataclass containing complete audit metadata:
```python
@dataclass
class PredictionOutput:
    prediction_id: str
    task: str
    model_id: str
    model_version: str
    timestamp: float
    dataset_domain: str
    prediction: Any
    scores: Dict[str, float]
    anomaly_score: Optional[float]
    confidence_status: str  # "HIGH", "MEDIUM", "LOW", "UNCALIBRATED"
    input_quality_status: str  # "PRISTINE", "IMPUTED", "DEGRADED"
    out_of_domain: bool
    contributing_features: List[Dict[str, Any]]
    explanation: str
    limitations: str
```

---

### 3. Model Governance & Versioning Architecture

Model artifacts are managed through the **SPECTAR Model Registry** (`ml/models/model_registry.py`):
1. **Unique Identifiers:** Every trained model is assigned an immutable ID: `SPECTAR_<TASK>_<ALGO>_V<MAJOR>.<MINOR>` (e.g., `SPECTAR_ANOMALY_ISO reorganizes_V1.0`).
2. **SHA-256 Checksumming:** When saved to `artifacts/models/`, the registry computes a cryptographic SHA-256 hash. During loading, the hash is recomputed; any byte discrepancy triggers an immediate security alert and halts loading.
3. **Approval Lifecycle:**
   - `EXPERIMENTAL`: Candidate model under development or hyperparameter search.
   - `VALIDATED`: Approved by automated validation criteria (zero data leakage, group cross-validation passed, explainability verified).
   - `REJECTED`: Fails validation thresholds or exhibits domain over-fitting.
   - `DEPRECATED`: Superseded by a newer validated release.

All registry entries are tracked in [data/manifests/model_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/model_registry.csv).

---

### 4. Integration with Backend Gateway

The inference service (`ml/inference/prediction_service.py`) acts as the single point of entry for the FastAPI backend:
- The backend never reads `.joblib` files directly from disk.
- The backend passes raw or preprocessed telemetry dictionaries to `PredictionService.predict(task_id, telemetry_payload)`.
- If a sensor channel is missing or if the input domain violates the AE330 whitelist, the service gracefully returns a structured payload with `out_of_domain = True` and clear diagnostic limitations, preventing server crashes.
