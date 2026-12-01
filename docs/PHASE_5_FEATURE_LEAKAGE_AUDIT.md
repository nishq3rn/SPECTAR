# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Feature Leakage Audit, Target Firewall & Temporal Monotonicity
**Document ID:** `SPEC-DOC-062`  
**Classification:** Machine Learning Security & Data Leakage Prevention Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/leakage_audit.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Leakage Vulnerabilities

Data leakage is the introduction of information about the target variable, future timesteps, or evaluation metadata into the model training feature matrix that would not legitimately be available during real-time flight inference. In aerospace predictive maintenance, data leakage produces deceptively optimistic offline benchmark scores that collapse catastrophically in flight testing.

The **SPECTAR Feature Leakage Auditor** (`FeatureLeakageAuditor`) enforces an automated security gate scanning seven distinct vulnerability vectors:

```
+----------------------------------------------------------------------------------------------------+
|                                SPECTAR 7-VECTOR LEAKAGE AUDIT MATRIX                               |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  Vector 1: Target Label Leakage                                                                    |
|  - Blocks columns containing "fault", "label", "anomaly", "target", "class"                        |
|                                                                                                    |
|  Vector 2: Ground Truth Channel Leakage                                                            |
|  - Blocks uncorrupted simulation channels with suffix "_gt" or "ground_truth"                      |
|                                                                                                    |
|  Vector 3: Scenario & Metadata Identifier Leakage                                                  |
|  - Blocks "scenario_id", "simulation_id", "flight_id", "tail_number", "random_seed"                |
|                                                                                                    |
|  Vector 4: Post-Hoc Maintenance Actions                                                            |
|  - Blocks "defect_remedy", "maintenance_action", "repair_flag"                                     |
|                                                                                                    |
|  Vector 5: Temporal Inversions & Non-Monotonicity                                                  |
|  - Audits time_sec to ensure dt = t[k] - t[k-1] > 0 (prevents time-travel leakage)                 |
|                                                                                                    |
|  Vector 6: Suspicious Label Correlation                                                            |
|  - Computes correlation |r| between features and numerical targets; flags |r| >= 0.99              |
|                                                                                                    |
|  Vector 7: Train-Validation-Test Split Boundary Integrity                                          |
|  - Enforces flight-level and scenario-level grouping (no row-shuffled random splits)               |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Forensic Audit of the 7 Leakage Vectors

#### Vector 1: Target Label Leakage
Target variables such as `fault_type`, `health_state`, `rul_hours`, or binary `is_anomaly` flags must exist solely as target columns in training matrices and must never be exposed to the model feature vector $X$. The audit scans all column names against blacklisted keywords:
$$\text{Keywords}_{\text{blacklist}} = \{\text{"fault"}, \text{"label"}, \text{"anomaly"}, \text{"target"}, \text{"health\_state"}, \text{"rul"}\}$$

#### Vector 2: Synthetic Ground Truth Leakage
In the Phase 4 Austro AE330 simulation, every measured sensor channel is accompanied by its underlying true uncorrupted physical state (e.g., `manifold_pressure_bar_gt` vs `manifold_pressure_bar`). Exposing `_gt` columns to AI models would allow the model to trivially compute sensor calibration drift by subtracting measured from ground truth, completely destroying the validity of sensor disambiguation tasks. All columns with suffix `_gt` or prefix `ground_truth` are quarantined as non-feature evaluation references.

#### Vector 3: Scenario & Metadata Leakage
Features must reflect physical engine phenomena, not arbitrary database keys. A model that learns that `scenario_id == SCEN_04` always correlates with wastegate failure will fail immediately on unseen flight data. The auditor enforces strict exclusion of:
$$\text{Metadata}_{\text{excluded}} = \{\text{"scenario\_id"}, \text{"simulation\_id"}, \text{"flight\_id"}, \text{"tail\_number"}, \text{"random\_seed"}\}$$

#### Vector 4: Post-Hoc Maintenance Actions
Maintenance database logs often record post-flight repairs (e.g., "spark plug replaced" or "oil topped up"). Using such fields as predictive inputs constitutes post-event leakage. All maintenance action fields are quarantined.

#### Vector 5: Temporal Inversions & Causality
The auditor evaluates timestamp series $t_k$:
$$\Delta t_k = t_k - t_{k-1}$$
If any $\Delta t_k < 0$, the recording contains time reversal (e.g., un-sorted concatenated flight logs). Such occurrences are flagged as `FAILED_TIME_REVERSAL`.

#### Vector 6: Suspicious Feature-Label Correlation
The auditor computes the Pearson correlation coefficient between every continuous feature and numerical targets:
$$|r_{x, y}| = \left|\frac{\text{Cov}(x, y)}{\sigma_x \sigma_y}\right| \ge 0.99$$
A feature exhibiting $|r| \ge 0.99$ with a target label indicates either a leaked derivative of the label or an un-quarantined ground truth parameter.

#### Vector 7: Group-Aware Partitioning
Random row shuffling across time-series data leaks past-future correlations across train and test folds. SPECTAR mandates that all train/validation/test partitions are split at the flight level (`flight_id`) or simulation scenario level (`scenario_id`), ensuring zero cross-recording leakage.

---

### 3. Verification & Testing

The leakage audit suite was formally executed in `test_feature_leakage_auditor`:
- Intentionally injected label columns (`fault_type_injection`, `piston_health_state_gt`, `simulation_id`) were flagged with 100% detection rate.
- Valid engine sensor channels (`engine_speed_rpm`, `oil_pressure_bar`) were verified as clean.
- Reversed timestamp sequences were detected and flagged with `is_causal = False`.
- All compiled model-ready datasets in `data/model_ready/` passed full leakage audits prior to release.
