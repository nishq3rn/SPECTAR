# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Model Governance, Lifecycle States & Cryptographic Checksumming
**Document ID:** `SPEC-DOC-078`  
**Classification:** Machine Learning Governance & Certification Specification  
**Subsystem:** Machine Learning / Model Governance (`ml/models/model_registry.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Model Lifecycle & Governance States

In aerospace predictive maintenance, a machine-learning model must never transition automatically into flight-service readiness merely because its training script executed without throwing an error.

SPECTAR establishes a formal **Model Lifecycle State Machine**:

```
+----------------------------------------------------------------------------------------------------+
|                                  SPECTAR MODEL LIFECYCLE GOVERNANCE                                |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|            [ Model Training Pipeline (ml/training/training_pipeline.py) ]                          |
|                                         |                                                          |
|                                         v                                                          |
|                             +-----------------------+                                              |
|                             |     EXPERIMENTAL      |                                              |
|                             | (Candidate Artifact)  |                                              |
|                             +-----------------------+                                              |
|                                         |                                                          |
|                     +-------------------+-------------------+                                      |
|                     |                                       |                                      |
|     Passes All Verification Gates          Fails Leakage, Robustness,                              |
|     (Leakage, Folds, Calibration)          or Domain Compatibility                                 |
|                     |                                       |                                      |
|                     v                                       v                                      |
|         +-----------------------+               +-----------------------+                          |
|         |       VALIDATED       |               |       REJECTED        |                          |
|         | (Approved for Flight) |               | (Archived / Non-Prod) |                          |
|         +-----------------------+               +-----------------------+                          |
|                     |                                                                              |
|           Superseded by Newer                                                                      |
|             Validated Model                                                                        |
|                     |                                                                              |
|                     v                                                                              |
|         +-----------------------+                                                                  |
|         |      DEPRECATED       |                                                                  |
|         | (Historical Reference)|                                                                  |
|         +-----------------------+                                                                  |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Mandatory Model Validation Gates

For a model to transition from `EXPERIMENTAL` to `VALIDATED`, it must satisfy five mandatory verification gates:
1. **Gate 1 (Leakage Audit):** Zero target labels, ground truth channels (`_gt`), or metadata identifiers present in the input feature vector (verified by `FeatureLeakageAuditor`).
2. **Gate 2 (Group Isolation):** Evaluated strictly via `GroupKFold` or `StratifiedGroupKFold` without temporal or adjacent window overlap across training and test partitions.
3. **Gate 3 (Baseline Superiority):** Advanced models (Random Forest, Gradient Boosting, Autoencoder) must demonstrate a statistically meaningful performance gain over simple baselines (Z-score, Logistic Regression).
4. **Gate 4 (Robustness Under Noise):** Macro F1 retention $\ge 90\%$ under $3\%$ additive Gaussian measurement noise.
5. **Gate 5 (Explainability & Sanity):** Top global feature importance channels must be physically grounded in aero-piston thermodynamics (e.g., boost ratio, CHT spread, oil delivery index).

---

### 3. Cryptographic Tamper-Proof Checksumming

To comply with software integrity standards, every model artifact is hashed using the SHA-256 algorithm upon serialization:
$$\text{Checksum} = \text{SHA256}(\text{Artifact File Bytes})$$
The checksum is permanently written into [model_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/model_registry.csv) and [experiment_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/experiment_registry.csv).

At runtime, `ModelLoader` recomputes the SHA-256 hash. If any byte discrepancy is detected (e.g., file corruption, disk bit-flip, or unauthorized modification), the model loader raises a security exception and refuses to initialize the artifact.
