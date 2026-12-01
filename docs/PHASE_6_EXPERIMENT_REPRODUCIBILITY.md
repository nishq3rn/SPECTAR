# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Experiment Reproducibility, Tracking Framework & Governance Protocols
**Document ID:** `SPEC-DOC-068`  
**Classification:** Machine Learning Operations (MLOps) & Experimental Rigor Specification  
**Subsystem:** Machine Learning Framework (`ml/experiments/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Reproducibility Standard

In mission-critical aerospace applications, an experimental result is valid only if another engineer can reproduce the exact model weights, predictions, and evaluation metrics from saved configuration files, fixed random seeds, and immutable dataset manifests.

Project SPECTAR enforces a strict **Reproducibility Contract**:
1. **Zero Ad-Hoc Scripting:** No model may be trained with inline hardcoded hyperparameters. Every experiment derives from a structured configuration dictionary or file.
2. **Fixed Random Seeds:** All stochastic operations (decision tree splits, random forest bagging, autoencoder weight initialization, PCA, train/test shuffling) are pinned to deterministic random seeds ($42$ standard baseline).
3. **Immutable Provenance:** Every experiment logs the exact input dataset path, feature registry version, split manifest, code commit, training wall-clock duration, and output model SHA-256 hash.
4. **Lightweight Native Tracking:** In compliance with repository constraints (avoiding heavy external SaaS trackers like MLflow or Weights & Biases), SPECTAR implements a standalone local experiment registry in [experiment_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/experiment_registry.csv).

---

### 2. Experiment Schema & Tracking Attributes

Every experiment execution records an unambiguous 19-attribute record:

| Attribute | Type | Description |
| :--- | :---: | :--- |
| `experiment_id` | String | Unique run identifier: `EXP_<TASK>_<ALGO>_<TIMESTAMP>` |
| `timestamp_utc` | String | ISO 8601 UTC timestamp of execution |
| `task_name` | String | Target AI task (`ANOMALY_DETECTION`, `FAULT_CLASSIFICATION`, etc.) |
| `dataset_id` | String | Source dataset identifier (`synthetic_ae330`, `root_engine_dataset`, etc.) |
| `source_domain` | String | Operational domain (`AERO_PISTON`, `GENERAL_AVIATION`, etc.) |
| `algorithm` | String | Underlying estimator (`IsolationForest`, `RandomForest`, `Autoencoder`, etc.) |
| `feature_count` | Integer | Total number of input features fed to the model |
| `training_sample_count` | Integer | Number of rows in training partition |
| `validation_sample_count`| Integer | Number of rows in validation partition |
| `test_sample_count` | Integer | Number of rows in test partition |
| `random_seed` | Integer | Integer random state ($42$) |
| `hyperparameters_json` | String | Serialized JSON dictionary of all tuned hyperparameters |
| `primary_metric_name` | String | Evaluation metric (`Macro_F1`, `PR_AUC`, `RMSE`, etc.) |
| `primary_metric_val` | Float | Quantitative score on holdout test set |
| `training_duration_s` | Float | Wall-clock execution time in seconds |
| `artifact_path` | String | Path to saved model file (`artifacts/models/...`) |
| `artifact_checksum` | String | Cryptographic SHA-256 hash of the `.joblib` file |
| `split_strategy` | String | Group-aware partitioning method (`GroupKFold`, etc.) |
| `status` | String | Execution outcome (`SUCCESS`, `FAILED`, `SUPERSEDED`) |

---

### 3. Training & Validation Governance Rules

#### 3.1 Training-Only Fitting Protocol
All data transformations (standard scaling, min-max scaling, imputation, learned baseline calculation) are fitted **strictly on training fold data**. Transform statistics ($\mu_{\text{train}}, \sigma_{\text{train}}$) are applied forward to validation and test data without re-estimation:
$$z_{\text{test}} = \frac{x_{\text{test}} - \mu_{\text{train}}}{\sigma_{\text{train}} + \epsilon}$$
Fitting scalers across the full dataset prior to splitting is classified as a severe causality breach and is flagged by `FeatureLeakageAuditor`.

#### 3.2 Threshold Optimization Firewall
Decision thresholds for anomaly detection (e.g., reconstruction error quantile $\tau$ or Isolation Forest contamination) must be tuned exclusively on the **validation partition**. Setting thresholds by maximizing test partition F1-score is strictly prohibited.

#### 3.3 Artifact Integrity & Tamper Protection
When a model is registered, its SHA-256 hash is permanently stamped in both `model_registry.csv` and `experiment_registry.csv`. At load time, `ModelLoader` verifies that the on-disk file hash matches the registry record, preventing silent bit-rot or unauthorized artifact modification.
