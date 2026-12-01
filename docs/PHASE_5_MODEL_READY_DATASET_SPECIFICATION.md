# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Model-Ready Dataset Specifications & Task-Specific Schemas
**Document ID:** `SPEC-DOC-063`  
**Classification:** Machine Learning Dataset Architecture Specification  
**Subsystem:** Machine Learning / Model Datasets (`ml/features/model_dataset_builder.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Architecture

To support the AI model development scheduled for Phase 6, Phase 5 compiles four dedicated, task-specific, model-ready datasets under `data/model_ready/`. 

Rather than dumping all features into a single monolithic CSV, each dataset is tailored to the exact requirements, mathematical constraints, and evaluation topologies of its target machine learning task. Each dataset is exported in dual formats:
1. **Apache Parquet (`.parquet`):** Columnar, binary, highly compressed, high-speed loading for production training.
2. **RFC 4180 CSV (`.csv`):** Accessible sample for rapid inspection and verification.
3. **Metadata JSON (`_metadata.json`):** Machine-readable schema definition, record count, feature count, and provenance hashes.

```
data/model_ready/
|-- anomaly_detection/
|   |-- anomaly_detection_model_ready.parquet (13,000 records, 267 features)
|   |-- anomaly_detection_model_ready.csv
|   +-- anomaly_detection_metadata.json
|-- fault_diagnosis/
|   |-- fault_diagnosis_model_ready.parquet (13,400 records, 175 features)
|   |-- fault_diagnosis_model_ready.csv
|   +-- fault_diagnosis_metadata.json
|-- sensor_disambiguation/
|   |-- sensor_disambiguation_model_ready.parquet (6,600 records, 175 features)
|   |-- sensor_disambiguation_model_ready.csv
|   +-- sensor_disambiguation_metadata.json
+-- rul_prognostics/
    |-- rul_prognostics_model_ready.parquet (20,631 records, 38 features)
    |-- rul_prognostics_model_ready.csv
    +-- rul_prognostics_metadata.json
```

---

### 2. Task 1: Unsupervised & Semi-Supervised Anomaly Detection

- **Directory:** [data/model_ready/anomaly_detection/](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/anomaly_detection/)
- **Total Records:** 13,000 samples.
- **Feature Count:** 267 features.
- **Target Application:** One-Class SVM, Deep Autoencoder, Isolation Forest, and Gaussian Mixture Models.
- **Data Composition:**
  - 10,000 nominal cruise and flight samples across real flight records (`root_engine_dataset`, `ngafid_fleet`) and synthetic nominal AE330 scenarios (`SCEN_01`, `SCEN_02`, `SCEN_03`).
  - 3,000 holdout anomaly samples reserved exclusively for out-of-distribution evaluation.
- **Key Feature Groups Included:** Full statistical rolling moments ($W=5, 10, 20$), temporal derivatives, condition-conditioned baseline residuals, and cross-sensor ratios.
- **Target Columns:** `is_anomaly` (binary: 0 = Nominal, 1 = Anomaly).

---

### 3. Task 2: Multi-Class Fault Classification & Root-Cause Diagnosis

- **Directory:** [data/model_ready/fault_diagnosis/](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/fault_diagnosis/)
- **Total Records:** 13,400 samples.
- **Feature Count:** 175 features.
- **Target Application:** LightGBM, XGBoost, Random Forest, and 1D Convolutional Neural Networks.
- **Data Composition:**
  - Curated flight runs covering 7 distinct operational health states:
    1. `NOMINAL`: Full operational baseline health across flight phases.
    2. `INTAKE_RESTRICTION_TURBO_LEAK`: Turbocharger intercooler hose leak / wastegate failure.
    3. `INJECTOR_CLOGGING`: Common-rail fuel injector nozzle fouling.
    4. `COOLING_RADIATOR_FOULING`: Coolant heat exchanger blockage leading to thermal runaway.
    5. `OIL_PUMP_DEGRADATION`: Lubrication pump volumetric loss and relief valve stiction.
    6. `PROPELLER_GOVERNOR_HUNTING`: Constant-speed propeller pitch governor oscillatory instability.
    7. `SENSOR_MEASUREMENT_FAULT`: Sensor calibration drift and transducer bias.
- **Key Feature Groups Included:** Cylinder thermal dispersion spreads, boost pressure ratios, oil delivery indices, fuel per kRPM, and AE330 observer residuals.
- **Target Columns:** `fault_type` (categorical string) and `fault_class_id` (integer encoded $0..6$).

---

### 4. Task 3: Sensor Fault vs Physical Plant Fault Disambiguation

- **Directory:** [data/model_ready/sensor_disambiguation/](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/sensor_disambiguation/)
- **Total Records:** 6,600 samples.
- **Feature Count:** 175 features.
- **Target Application:** Binary and multi-head classifiers determining whether an anomalous reading is an avionics instrumentation failure or genuine engine damage.
- **Data Composition:**
  - 3,000 samples of physical mechanical faults (wastegate leak, radiator fouling, injector clog).
  - 3,000 samples of synthetic transducer failures (bias drift, Gaussian noise burst, frozen ADC).
  - 600 baseline nominal samples.
- **Key Feature Groups Included:** Observer residuals coupled with inter-sensor parity (e.g., CHT spread vs coolant gradient vs observer residual). If CHT spikes but coolant and observer residuals remain nominal, it is classified as a sensor thermocouple failure.
- **Target Columns:** `failure_mode_type` (`PHYSICAL_PLANT_FAULT`, `TRANSDUCER_SENSOR_FAULT`, `NOMINAL`).

---

### 5. Task 4: Remaining Useful Life (RUL) Prognostics

- **Directory:** [data/model_ready/rul_prognostics/](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/rul_prognostics/)
- **Total Records:** 20,631 samples.
- **Feature Count:** 38 features.
- **Target Application:** Recurrent Neural Networks (LSTM/GRU), Temporal Convolutional Networks (TCN), and Gradient Boosted Survival Trees.
- **Data Composition:**
  - Run-to-failure degradation trajectories from multi-flight fleets.
  - Normalized piecewise linear Remaining Useful Life targets:
    $$\text{RUL}_{\text{piecewise}}[k] = \min(\text{RUL}_{\text{linear}}[k], \text{RUL}_{\text{cap}})$$
    where $\text{RUL}_{\text{cap}} = 125.0\,\text{hours}$.
- **Key Feature Groups Included:** Monotonically evolving degradation indicators, causal rolling linear trends ($\beta_1$), exponential moving averages, and cumulative persistence counters.
- **Target Columns:** `rul_hours` (continuous float).

---

### 6. Manifest & Traceability Links

All model-ready dataset specifications and file locations are recorded in the central platform registry:
- [model_dataset_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/model_dataset_registry.csv)
- [anomaly_detection_metadata.json](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/anomaly_detection/anomaly_detection_metadata.json)
- [fault_diagnosis_metadata.json](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/fault_diagnosis/fault_diagnosis_metadata.json)
- [sensor_disambiguation_metadata.json](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/sensor_disambiguation/sensor_disambiguation_metadata.json)
- [rul_prognostics_metadata.json](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/model_ready/rul_prognostics/rul_prognostics_metadata.json)
