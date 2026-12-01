# Project SPECTAR — Intelligent Preprocessing Strategy & Architectural Framework
**Document ID:** `SPEC-DOC-031`  
**Phase:** `Phase 3: Intelligent Data Preprocessing & Model-Ready Dataset Preparation`  
**Classification:** Core Aerospace Data Engineering Architecture  
**Revision:** `1.0.0`  
**Author:** Senior Aerospace Data Engineering & Systems Architecture Team  
**Date:** `2026-11-16`  
**Status:** `APPROVED FOR MODEL-READY ARTIFACT GENERATION`

---

## 1. Executive Summary & Foundational Tenets

Project **SPECTAR** (*AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero-Piston Engines used in MALE UAVs*) requires transforming heterogeneous real-world propulsion and flight datasets into scientifically grounded, clean, and model-ready structures. 

Preprocessing in aerospace systems software is fundamentally distinct from generic machine-learning data cleaning. Engine health assessment depends critically upon recognizing physical degradation signatures, thermodynamics boundary crossings, and fluid-dynamic transients. Blind preprocessing—such as global mean imputation, arbitrary outlier trimming, non-causal smoothing filters, or random train/test shuffling—destroys physical signal integrity, introduces catastrophic data leakage, and invalidates real-time digital twin operations.

This strategy establishes five non-negotiable principles:
1. **Dataset-Specific Processing Pipelines:** No cross-domain data pooling or forced universal tabular schemas. Each dataset preserves its physical identity and is processed according to its domain reality.
2. **Strict Raw Data Immutability:** Raw source archives remain 100% read-only. All transformations are strictly staged from raw to `data/interim/<dataset_id>/` to `data/processed/<dataset_id>/`.
3. **Temporal Causality & Online Feasibility:** Ingestion, filtering, and imputation methods must only rely on past and current observations ($t \le t_{now}$). No future backward lookahead is permitted in real-time features.
4. **Physical Signal Preservation:** Outliers representing extreme physical states (e.g. cylinder overheating, detonation pressure spikes) are flagged in diagnostic masks, never silently deleted or truncated.
5. **Zero Data Leakage Group Partitioning:** Train, validation, and test splits are strictly grouped by natural units (flights, engine units, test cycles) to prevent intra-flight or cross-cycle correlation leakage.

---

## 2. Preprocessing Architecture & Pipeline Staging

```
+--------------------------------------------------------------------------------------------------+
|                                PROJECT SPECTAR PREPROCESSING ARCHITECTURE                         |
+--------------------------------------------------------------------------------------------------+
                                                 |
                                     [RAW DATA ARCHIVES] (Immutable)
                                                 |
                         +-----------------------v-----------------------+
                         | 1. Schema Validation (SchemaValidator)        |
                         |    - Required channels presence               |
                         |    - Data type & numeric integrity checks     |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 2. Temporal Processing (TimestampProcessor)   |
                         |    - Monotonicity & zero-jump audit           |
                         |    - Non-uniform dt analysis & gap detection  |
                         |    - Standardized elapsed time vector         |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 3. Unit Standardisation (UnitConverter)       |
                         |    - SI / Aerospace standard conversion       |
                         |    - Preserves raw channel + standardized col |
                         +-----------------------+-----------------------+
                                                 |
                                      [data/interim/<dataset_id>]
                                                 |
                         +-----------------------v-----------------------+
                         | 4. Missing Value Handling (MissingValueHandler)|
                         |    - Causal forward fill (bounded gap <= 5s)  |
                         |    - Explicit binary indicator masks (_isna)  |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 5. Outlier Analysis (OutlierAnalyzer)         |
                         |    - Physical bounds checks (Austro AE330)   |
                         |    - Statistical IQR fences                   |
                         |    - Flagging without row loss                |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 6. Signal Conditioning (SignalFilter)         |
                         |    - Causal exponential moving average (EMA)  |
                         |    - Zero lookahead digital filtering         |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 7. Operating Regimes (OperatingCondition)     |
                         |    - Flight phase segmentation (TAXI..APPR)   |
                         |    - Engine load regime binning (IDLE..MAX)   |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 8. Label Formulation (LabelPreparer)          |
                         |    - is_anomaly (0/1), fault_category, RUL    |
                         |    - 100% raw label provenance preservation   |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 9. Leakage-Free Splitting (DatasetSplitter)   |
                         |    - Group-based splitting (flight_id / unit) |
                         |    - Zero cross-partition overlap             |
                         +-----------------------+-----------------------+
                                                 |
                         +-----------------------v-----------------------+
                         | 10. Audit & Manifest Compilation (Validator)  |
                         |    - Retention, bounds, and split validation  |
                         |    - Generation of 9 manifest CSV registries  |
                         +-----------------------+-----------------------+
                                                 |
                                    [data/processed/<dataset_id>]
```

---

## 3. Preprocessing Component Responsibilities

| Component | Class Name | Primary Responsibility | Critical Safeguard |
|---|---|---|---|
| Schema Validation | `SchemaValidator` | Confirms required telemetry channels and float types. | Blocks pipeline execution if critical sensors are absent. |
| Timestamp Processing | `TimestampProcessor` | Enforces strictly increasing time and flags gaps. | Converts arbitrary date strings/epochs to elapsed flight seconds. |
| Unit Conversion | `UnitConverter` | Converts temperature (°C), pressure (bar), speed (RPM). | Retains original channel names alongside converted outputs. |
| Missingness Handling | `MissingValueHandler` | Imputes short sensor gaps causally. | Creates explicit `_isna` binary indicator columns; rejects fabrication. |
| Outlier Analysis | `OutlierAnalyzer` | Evaluates sensor values against certified bounds. | Flags anomalous rows in `_outlier_flag` without dropping rows. |
| Signal Filtering | `SignalFilter` | Mitigates high-frequency transducer noise. | Employs strictly causal single-pass EMA ($\alpha=0.2$ to $0.3$). |
| Operating Conditions | `OperatingConditionClassifier` | Identifies flight phase and engine load regime. | Enables phase-conditioned anomaly thresholds and baseline indexing. |
| Label Preparation | `LabelPreparer` | Formulates binary, multiclass, and RUL targets. | Preserves original raw label strings for 100% auditability. |
| Dataset Splitting | `DatasetSplitter` | Allocates flights/engines into train/val/test splits. | Guarantees zero group overlap across data partitions. |
| Quality Validation | `ProcessedDataValidator` | Verifies data retention, missingness, and leakage. | Rejects processed artifacts failing certified quality gates. |

---

## 4. Multi-Tier Target Evidentiary Integration

Project SPECTAR leverages an evidentiary tiering strategy to ensure that distinct dataset characteristics are never confused:

1. **Tier 1 (Aero-Piston Flight Reality):** `ngafid_fleet` provides genuine in-flight general aviation telemetry (CHT, EGT, OilP, OilT, RPM, Fuel Flow). Preprocessing standardizes units, derives flight phases, and groups splits strictly by flight ID.
2. **Tier 2 (High-Frequency Engine Bench Testing):** `liu_ice` (20 Hz automotive dyno) provides high-resolution transient dynamics (intake/exhaust pressures, temperatures). Preprocessing synchronizes fault onsets using `wltp_fault_time.txt` and groups by cycle run.
3. **Tier 2 (Degradation & Marine Benchmarking):** `marine_engine` provides multi-cylinder in-cylinder peak pressures and component degradation scenarios. Preprocessing skips symbol/unit header lines and groups by scenario run.
4. **Tier 3 (Simulation & Calibrated Replay):** `root_engine_dataset` (Austro AE330 1 Hz calibrated replay) provides baseline digital twin behavior across nominal and injected fault modes.
5. **Methodological Benchmarks:** `nasa_cmapss` establishes verified algorithms for Remaining Useful Life (RUL) estimation with piecewise linear targets capped at 125 cycles; `alfa_uav` provides autonomous flight dynamics and stall/spin recovery IMU baselines.

---

## 5. Artifact Directory Structure

Processed data is stored under versioned, isolated directories:
```
data/
├── interim/
│   ├── engine_fault_db/interim_standardized.csv
│   ├── liu_ice/interim_standardized.parquet
│   └── root_engine_dataset/interim_standardized.csv
├── processed/
│   ├── alfa_uav/processed_alfa_uav.parquet
│   ├── engine_fault_db/processed_engine_fault_db.parquet
│   ├── liu_ice/processed_liu_ice.parquet
│   ├── marine_engine/processed_marine_engine.parquet
│   ├── nasa_cmapss/processed_nasa_cmapss.parquet
│   ├── ngafid_fleet/processed_ngafid_fleet.parquet
│   └── root_engine_dataset/processed_engine_dataset.parquet
└── manifests/
    ├── preprocessing_config_registry.csv
    ├── unit_conversion_registry.csv
    ├── missingness_report.csv
    ├── outlier_investigation_registry.csv
    ├── processing_exclusion_registry.csv
    ├── processed_dataset_registry.csv
    ├── feature_source_registry.csv
    ├── data_split_registry.csv
    └── processing_execution_registry.csv
```

All preprocessing modules are fully covered by automated regression tests in `tests/test_preprocessing_pipeline.py` achieving **100% pass rate** in standard CI/CD execution.
