# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Feature Selection Strategy, Collinearity Pruning & Relevance Ranking
**Document ID:** `SPEC-DOC-061`  
**Classification:** Machine Learning Data Architecture Specification  
**Subsystem:** Machine Learning / Feature Selection (`ml/features/feature_selection.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Selection Strategy & Objectives

Generating a rich engineering feature space produces comprehensive coverage of thermal, mechanical, pressure, fuel, and temporal phenomena. However, unpruned feature spaces suffer from:
1. **The Curse of Dimensionality:** Increased parameter counts in downstream AI models, requiring larger training sample sizes to achieve convergence.
2. **Computational Latency in Real-Time Avionics:** Edge computers on MALE UAVs (e.g., NVIDIA Jetson Orin or embedded FADEC coprocessors) have strict throughput budgets.
3. **Multicollinearity & Instability:** Inverting near-singular covariance matrices creates unstable feature importance attributions in tree-based and linear models.

The **SPECTAR Feature Selection Subsystem** (`FeatureSelector`) applies a multi-stage screening strategy to retain the most physically interpretable, informative, and mathematically robust features.

---

### 2. Multi-Stage Selection Pipeline

```
+----------------------------------------------------------------------------------------------------+
|                                 MULTI-STAGE FEATURE SCREENING PIPELINE                             |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ Candidate Feature Space ] (~270 raw & engineered channels)                                      |
|             |                                                                                      |
|             v                                                                                      |
|  STAGE 1: LOW-VARIANCE THRESHOLD FILTERING                                                         |
|  - Computes sample variance: Var(x) = s_x^2                                                        |
|  - Drops features with Var(x) < 1e-5 (constants, static flags, unvarying states)                   |
|  - Retains ~90-95% of active dynamic signals                                                       |
|             |                                                                                      |
|             v                                                                                      |
|  STAGE 2: COLLINEARITY REDUNDANCY PRUNING (|r| >= 0.98)                                            |
|  - Computes pairwise absolute correlation matrix                                                   |
|  - For each pair (A, B) where |r_AB| >= 0.98, drops one feature using an                           |
|    Aerospace Interpretability Priority Hierarchy:                                                  |
|    Priority 1: Base physical states (RPM, MAP, Fuel Flow, Oil Pressure)                            |
|    Priority 2: First-principles ratios (Boost ratio, EGT/CHT ratio, Oil-to-RPM index)              |
|    Priority 3: Digital twin observer residuals (r_rpm, r_map, r_fuel, r_oil)                       |
|    Priority 4: Primary rolling statistics (Mean W=10, Std W=10)                                    |
|    Priority 5: Redundant sliding windows (Mean W=5 dropped if Mean W=10 retained)                 |
|             |                                                                                      |
|             v                                                                                      |
|  STAGE 3: TASK-SPECIFIC CANDIDATE ALIGNMENT                                                        |
|  - Maps retained features to target operational tasks:                                             |
|    * Task 1: Anomaly Detection (Broad baseline coverage)                                           |
|    * Task 2: Fault Diagnosis (Multi-cylinder parity, boost, thermal spreads)                       |
|    * Task 3: Sensor Disambiguation (Observer residuals vs raw measurements)                        |
|    * Task 4: RUL Prognostics (Monotonic wear indicators, friction trends)                          |
|             |                                                                                      |
|             v                                                                                      |
|  [ Machine-Readable Selection Manifest ] (data/manifests/feature_selection_candidates.csv)          |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. Engineering Interpretability Priority Rules

When two features exhibit near-perfect correlation ($|r| \ge 0.98$), feature selection must never make an arbitrary or non-deterministic choice. SPECTAR enforces a strict **Domain Interpretability Hierarchy**:

1. **Physical Grounding over Abstract Polynomials:** Direct thermodynamic ratios (e.g., `map_to_throttle_ratio` or `boost_ratio`) are preserved over generic rolling polynomial features.
2. **Observer Residuals over Raw Measurements:** When diagnosing mechanical faults, the observer residual (which strips away the normal flight-phase operating point) is prioritized over raw temperature or pressure channels.
3. **Longer Horizon Statistical Windows:** Rolling mean $W=10$ is prioritized over rolling mean $W=5$ as it provides superior rejection of sensor measurement flutter without introducing excessive phase lag.
4. **Dimensionless Ratios over Scaled Quantities:** Ratios such as RPM stability CV ($\sigma / \bar{N}$) are preserved over raw RPM standard deviation as they naturally normalize across engine speed regimes.

---

### 4. Manifest & Verification

The output of the selection process is catalogued in [feature_selection_candidates.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/feature_selection_candidates.csv), recording:
- `feature_name`: Canonical feature identifier.
- `variance`: Computed sample variance.
- `is_variance_retained`: Binary retention flag under variance threshold $10^{-5}$.
- `collinear_with`: Paired feature name if collinearity threshold ($0.98$) was breached.
- `correlation_value`: Pairwise Pearson correlation coefficient.
- `selection_recommendation`: `RETAIN_PRIMARY`, `PRUNE_COLLINEAR`, or `REJECT_LOW_VARIANCE`.

The logic was verified in `test_feature_validator_and_selector` in the automated test suite.
