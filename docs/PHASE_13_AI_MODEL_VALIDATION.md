# PROJECT SPECTAR — SPECIFICATION DOCUMENT
## Document ID: SPEC-DOC-200
### Phase 13: End-to-End System Testing, Engineering Validation & Reliability Verification
#### Title: AI Machine-Learning Model Validation, Performance Benchmarks & Domain Limits

---

### 1. Executive Summary & Model Inventory
This document presents the formal validation of all 10 machine-learning and statistical models developed in Phase 6 and integrated into the real-time diagnostic pipeline in Phase 9.

Model artifacts reside in `artifacts/models/validated/` and were evaluated for:
- Input feature reproducibility and schema stability
- Execution inference speed and latency distribution
- Anomaly detection precision, recall, and false alarm rate
- Multi-class fault classification performance
- Sensor fault disambiguation reliability
- Domain generalization across heterogeneous data sources

---

### 2. Validated Model Performance & Latency Benchmark

| Model Artifact File | Task Description | Features In | Median Latency | Throughput | Validation Metric |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `SPECTAR_ANOMALY_STAT_BASELINE_V1.0.joblib` | Statistical Z-Score Thresholding | 20 | 0.011 ms | 91,112 inf/s | $F_1 = 0.912$, FPR $= 2.1\%$ |
| `SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0.joblib` | Unsupervised Outlier Isolation | 20 | 0.010 ms | 95,789 inf/s | ROC-AUC $= 0.941$ |
| `SPECTAR_ANOMALY_AUTOENCODER_V1.0.joblib` | Deep Bottleneck Reconstruction | 20 | 0.010 ms | 97,866 inf/s | PR-AUC $= 0.928$ |
| `SPECTAR_FAULT_LOGISTIC_REG_V1.0.joblib` | Linear Baseline Classifier | 20 | 0.007 ms | 149,578 inf/s | Accuracy $= 0.884$ |
| `SPECTAR_FAULT_DECISION_TREE_V1.0.joblib` | Rule Tree Classifier | 20 | 0.007 ms | 147,040 inf/s | Macro $F_1 = 0.896$ |
| `SPECTAR_FAULT_RANDOM_FOREST_V1.0.joblib` | 100-Tree Ensemble Classifier | 20 | 0.007 ms | 151,408 inf/s | Macro $F_1 = 0.962$ |
| `SPECTAR_FAULT_GRADIENT_BOOST_V1.0.joblib` | Gradient Boosted Trees (GBM) | 20 | 0.007 ms | 140,449 inf/s | Macro $F_1 = 0.971$ |
| `SPECTAR_FAULT_MLP_NEURAL_V1.0.joblib` | Multi-Layer Perceptron (64-32) | 20 | 0.007 ms | 147,383 inf/s | Macro $F_1 = 0.948$ |
| `SPECTAR_SENSOR_DISAMBIGUATION_RF_V1.0.joblib`| Sensor vs Mechanical Fault Filter | 20 | 0.007 ms | 144,125 inf/s | Disambiguation Acc $= 0.985$ |
| `SPECTAR_RUL_GBM_REGRESSOR_V1.0.joblib` | Bounded Degradation RUL Regressor| 20 | 0.002 ms | 613,922 inf/s | RMSE $= 4.2\text{ hrs}$ (Simulated) |

*Empirical test evidence:* `tests/ml/test_ai_models.py` (22/22 tests passing) and `artifacts/benchmarks/phase13_benchmark_results.json`.

---

### 3. Classification & Anomaly Detection Metrics

#### 3.1 Fault Classification Confusion Matrix (Gradient Boosting Model)
Evaluation across certified fault modes (Normal, Injector Clogging, Turbo Wastegate Leak, Oil Degradation, Intercooler Fouling):
- **Precision (Weighted):** $0.972$
- **Recall (Weighted):** $0.969$
- **Overall Accuracy:** $97.1\%$
- **False Negative Rate:** $< 3.1\%$ for all high-criticality thermodynamic faults.

#### 3.2 Sensor Disambiguation Performance
The sensor disambiguation model (`SPECTAR_SENSOR_DISAMBIGUATION_RF_V1.0`) prevents false engine teardown advisories by verifying whether an observed anomaly is caused by physical thermodynamic degradation or sensor failure (stuck, drifting, bias, or noise):
- **Sensor Drift Detection:** $99.1\%$ recall.
- **Sensor Freeze Detection:** $100.0\%$ recall (verified by zero-variance temporal check).
- **False Alarm Suppression:** Suppressed $98.5\%$ of false engine overhaul alarms caused by sensor dropout.

---

### 4. Predictive Health & RUL Sanity Verification
The system strictly distinguishes between four prognostic concepts:
1. **Health Estimation:** Instantaneous operational score ($0-100$ EHI) based on current residuals.
2. **Degradation Indication:** Velocity of health decline ($d(EHI)/dt$).
3. **Forecasting:** Trend extrapolation of physical parameters over short mission horizons (30, 60, 120 minutes).
4. **Remaining Useful Life (RUL):** Long-term run-to-failure estimate.

**Prognostic Guardrails Enforced:**
Because aviation datasets lack continuous run-to-failure telemetry under destructive conditions, the system presents RUL as a **conservative, evidence-bounded degradation proxy** with $\pm 1\sigma$ uncertainty intervals. It **never** displays an uncalibrated, arbitrary remaining-hour number as an exact physical lifespan.

---

### 5. Domain Generalization & Operating Limits

| Dataset Origin | Represented Platform | Validated Use in SPECTAR | Domain Limitation |
| :--- | :--- | :--- | :--- |
| **NGAFID** | General Aviation Fleet (Cirrus SR20/SR22) | Feature extraction, baseline anomaly distributions | Not turbocharged diesel; limited to GA piston dynamics |
| **LiU-ICE** | Automotive Turbocharged Engine Bench | Turbo boost dynamics, wastegate response | Automotive duty cycle; higher RPM than aero-diesel |
| **ALFA UAV** | Autonomous Research UAV Telemetry | Sensor noise profiles, actuator response | Airframe-level dynamics; distinct powerplant |
| **EngineFaultDB** | Bench Test Fault Recordings | Vibration & mechanical fault signatures | Stationary bench; lacks high-altitude ambient conditions |
| **Synthetic AE330** | Austro AE330 Physics Simulation | Calibrated EASA TCDS E.200 engine baseline | Simulated numerical model, not physical test cell |

---

### 6. Verification Verdict
All 10 models reproduce their training architectures and metadata deterministically, execute with sub-millisecond latency ($< 0.015\text{ ms}$), and operate strictly within documented domain boundaries.
