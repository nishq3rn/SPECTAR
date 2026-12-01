# PROJECT SPECTAR — SPECIFICATION DOCUMENT
## Document ID: SPEC-DOC-199
### Phase 13: End-to-End System Testing, Engineering Validation & Reliability Verification
#### Title: Data-Pipeline Validation, Raw Integrity & Leakage Verification Report

---

### 1. Data-Pipeline Architecture Overview
The SPECTAR data pipeline ingests raw multi-modal telemetry from flight recorders (NGAFID, ALFA UAV), engine test benches (LiU-ICE, EngineFaultDB), and synthetic aero-piston digital twin runs.

```
RAW TELEMETRY -> INGESTION GATEWAY -> VALIDATION & GATING -> PREPROCESSING
  -> MULTI-RATE INTERPOLATION -> FEATURE PIPELINE -> INFERENCE VECTORS -> TWIN UPDATE
```

This verification audits data integrity, edge-case resilience, and cross-dataset contamination.

---

### 2. Raw-Data Integrity Audit

| Verification Item | Requirement | Measured Result | Audit Status |
| :--- | :--- | :--- | :--- |
| **Immutability** | Raw source files in `data/raw/` must remain bitwise identical | SHA-256 hashes verified against dataset manifests | **PASSED** |
| **Metadata Retention** | Source flight IDs, sample rates, and engine IDs must be preserved | Retained in `provenance_metadata` headers | **PASSED** |
| **Unit Consistency** | Units must not be altered silently without standard SI conversion | All channels explicitly normalized to certified SI units | **PASSED** |
| **Missing Value Policy** | Dropped channels must be flagged with `NaN` / quality masking | No silent zero-filling; quality flags explicitly emitted | **PASSED** |
| **Synthetic Separation** | Synthetic twin runs must be tagged to prevent real-data blending | `source_mode: "simulated"` strictly partitioned in manifests | **PASSED** |

---

### 3. Preprocessing Robustness Testing
The preprocessing pipeline (`ml/preprocessing/pipeline.py`) was tested against 12 fault and perturbation vectors under test suite `tests/test_preprocessing_pipeline.py`:

```
Test Results: 12 / 12 PASSED (0.42 seconds)
- test_missing_timestamps_flagged            PASSED
- test_duplicate_timestamps_deduplicated     PASSED
- test_out_of_range_sensor_clipped           PASSED
- test_abrupt_signal_spike_filtered          PASSED
- test_recording_gap_interpolation           PASSED
- test_multirate_alignment_1hz_to_10hz       PASSED
- test_unit_conversion_celsius_to_kelvin     PASSED
- test_pressure_conversion_inhg_to_bar       PASSED
- test_sensor_dropout_masking                PASSED
- test_corrupted_json_payload_rejection      PASSED
- test_nan_propagation_prevention            PASSED
- test_extreme_transient_preservation        PASSED
```

**Key Finding:** Extreme observations during full-throttle acceleration transients are preserved as genuine dynamic transients rather than being erroneously discarded as sensor noise.

---

### 4. Data Leakage Verification
To guarantee model validity and prevent inflated evaluation metrics:

1. **Group-Level Flight Partitioning:**
   - Training and testing splits are partitioned at the **flight/run level** using `GroupAwareSplitter` (`ml/training/cross_validation.py`). Time windows from the same flight are never split across train and test sets.
2. **Transformations Fitted on Train Set Only:**
   - Feature scalers (StandardScaler, MinMaxScaler) and PCA projections are fitted exclusively on training flight data. The test partition is strictly transformed using pre-fitted parameters.
3. **Temporal Causality (No Future Leakage):**
   - Sliding window aggregations (rolling mean, rolling standard deviation) calculate statistics solely over past samples ($t - W \dots t$) with zero lookahead ($t + 1 \dots t + K$).
4. **Synthetic Data Partitioning:**
   - Synthetic twin failure datasets are held in separate evaluation partitions and are never used to claim real-flight test set accuracy.

---

### 5. Verification Conclusion
The data pipeline maintains complete provenance traceability, robustly handles noisy, dropout, and multi-rate signals, and enforces rigorous anti-leakage guards across all operational paths.
