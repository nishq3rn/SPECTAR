# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 5 Feature Engineering Strategy & Architecture Blueprint
**Document ID:** `SPEC-DOC-054`  
**Classification:** Aerospace Systems Architecture Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Executive Summary & Purpose

Phase 5 establishes the engineering feature extraction and dataset preparation layer for **PROJECT SPECTAR** (*AI-Enabled Real-Time Digital Twin System for Health Monitoring, Fault Prediction and Mission Reliability Enhancement of Aero-Piston Engines used in MALE UAVs*). 

The primary purpose of this subsystem is to transform validated, quality-controlled engine telemetry from Phase 3 (`data/processed/`) and physics-based synthetic simulations from Phase 4 (`data/synthetic/`) into physically meaningful, mathematically rigorous, strictly causal, and model-ready representations.

Feature engineering within SPECTAR is explicitly **not** an unconstrained statistical aggregation exercise (e.g., computing blind rolling averages or maximums over every raw column). Instead, it operates on aero-thermodynamic principles, mechanical rotating assembly dynamics, fluid mechanics, heat transfer laws, and observer residuals derived from the Austro AE330 reference engine model.

```
+----------------------------------------------------------------------------------------------------+
|                               PROJECT SPECTAR FEATURE PIPELINE ARCHITECTURE                         |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [Real Engine Telemetry]              [Synthetic Simulation Scenarios]                             |
|  (data/processed/)                    (data/synthetic/)                                            |
|       |                                    |                                                       |
|       v                                    v                                                       |
|  +----------------------------------------------------------------------------------------------+  |
|  | SENSOR SEMANTIC MAPPING LAYER (SensorSemanticMapper)                                         |  |
|  | - Standardizes heterogenous column names (e.g., "E1 RPM", "Engine Speed", "rpm" -> engine_rpm) |  |
|  | - Preserves original source column names and physical units immutably                        |  |
|  +----------------------------------------------------------------------------------------------+  |
|       |                                                                                            |
|       +------------------------------------+---------------------------------------------------+    |
|       |                                    |                                                   |    |
|       v                                    v                                                   v    |
|  +---------------------------+  +---------------------------+  +---------------------------------+  |
|  | STATISTICAL & TEMPORAL    |  | SUBSYSTEM PHYSICALS       |  | OPERATING CONDITION & COUPLING  |  |
|  | - Causal Rolling Moments  |  | - Multi-Cylinder Thermal  |  | - Flight Regime Classifier      |  |
|  | - First Differences dx/dt |  | - Rotational Hunting CV   |  | - Conditioned Residuals         |  |
|  | - Linear Trends & EMA     |  | - Turbo Boost & Oil Ratio |  | - Inter-Sensor Discrepancy      |  |
|  +---------------------------+  +---------------------------+  +---------------------------------+  |
|       |                                    |                                                   |    |
|       +------------------------------------+---------------------------------------------------+    |
|       |                                                                                            |
|       v                                                                                            |
|  +----------------------------------------------------------------------------------------------+  |
|  | REFERENCE OBSERVER RESIDUALS (ReferenceModelFeatureExtractor)                                |  |
|  | - Digital Twin Observer Delta = Measured - MVEM_Predicted                                    |  |
|  | - STRICT DOMAIN FIREWALL: Blocks marine diesel, turbofan, and electric UAV data              |  |
|  +----------------------------------------------------------------------------------------------+  |
|       |                                                                                            |
|       v                                                                                            |
|  +----------------------------------------------------------------------------------------------+  |
|  | QUALITY AUDITING & SELECTION (FeatureValidator, FeatureSelector, FeatureLeakageAuditor)     |  |
|  | - Zero/Near-Zero Variance Screening | Collinearity Pruning (|r| > 0.98)                      |  |
|  | - Strict Leakage Firewall: Quarantines target labels, ground truth (_gt), and metadata IDs    |  |
|  +----------------------------------------------------------------------------------------------+  |
|       |                                                                                            |
|       v                                                                                            |
|  +----------------------------------------------------------------------------------------------+  |
|  | MODEL-READY DATASET BUILDER (ModelReadyDatasetBuilder)                                       |  |
|  | - Task 1: Anomaly Detection (13,000 samples, 267 features)                                   |  |
|  | - Task 2: Fault Diagnosis (13,400 samples, 175 features)                                     |  |
|  | - Task 3: Sensor Disambiguation (6,600 samples, 175 features)                                 |  |
|  | - Task 4: RUL Prognostics (20,631 samples, 38 features)                                      |  |
|  +----------------------------------------------------------------------------------------------+  |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Core Architectural Principles & Engineering Rules

To ensure technical credibility, reproducibility, and aerospace safety compliance, the feature subsystem enforces seven mandatory architectural rules:

#### Rule 1: Strict Temporal Causality (Zero Future Leakage)
In live UAV avionics and MALE flight operations, inference must execute strictly on past and present telemetry:
$$x[k] = f\Big(y[k], y[k-1], \dots, y[k - W + 1]\Big)$$
Centred rolling windows, forward-looking interpolations, bidirectionally smoothed filters, and global dataset scalers that incorporate future timesteps are strictly banned. All window functions operate backward with explicit window sizes $W$ and causality verification unit tests.

#### Rule 2: Sensor-Semantic Mapping with Source Immutability
Heterogeneous datasets utilize divergent channel labels (e.g., `E1 RPM` in NGAFID, `rpm` in Liu ICE, `Engine Speed` in Marine Diesel, and `engine_rpm` in synthetic AE330). The `SensorSemanticMapper` maps raw identifiers to canonical physical semantics (`engine_speed_rpm`, `manifold_pressure_bar`, `oil_temperature_c`, etc.) without altering or deleting the raw columns, maintaining full provenance back to source recordings.

#### Rule 3: Operating-Condition Conditioning (Regime-Aware Baselines)
An engine operating at 95% throttle during maximum climb naturally generates high cylinder head temperatures (CHT $\approx 155\,^\circ\text{C}$), high exhaust gas temperatures (EGT $\approx 820\,^\circ\text{C}$), and high fuel flow ($39\,\text{L/h}$). The same values during idle would signify catastrophic thermal runaway. Evaluating static thresholds produces intolerable false alarm rates. SPECTAR extracts condition-conditioned residual deviations:
$$\Delta x[k] = x[k] - \bar{x}_{\text{baseline}}\big(\text{Regime}[k]\big)$$
where $\text{Regime} \in \{\text{IDLE}, \text{TAKEOFF}, \text{CLIMB}, \text{CRUISE}, \text{LOITER}, \text{DESCENT}\}$.

#### Rule 4: Domain Mismatch Firewall
The Austro AE330 Mean Value Engine Model (developed in Phase 4) is a 2.0-liter, 4-cylinder, turbocharged common-rail aero-diesel powerplant. Applying its observer equations to a 3-cylinder research testbench (`liu_ice`), a high-speed marine diesel engine (`marine_engine`), a turbofan (`nasa_cmapss`), or an electric aircraft (`alfa_electric_uav`) is physically invalid. The `ReferenceModelFeatureExtractor` maintains a strict domain compatibility firewall: non-compatible sources receive an explicit zero-vector residual and an indicator flag `is_reference_model_compatible = 0`.

#### Rule 5: Transducer vs Plant Disambiguation
A vital mission reliability requirement is distinguishing between an actual mechanical/thermodynamic degradation and a failed sensor probe (e.g., thermocouple open circuit or transducer drift). SPECTAR couples multi-cylinder parity, cross-sensor balance, and reference observer residuals to empower downstream models to separate sensor bias from mechanical plant failure.

#### Rule 6: Real-Time Streaming Compatibility
All feature extractors maintain an $O(1)$ to $O(W)$ computational complexity profile. The `RealTimeFeatureBuffer` implements circular ring buffers (`collections.deque`) allowing single-step telemetry packet updates without memory reallocation or full DataFrame recomputation.

#### Rule 7: Complete Traceability via Machine-Readable Manifests
Every engineered feature is catalogued with an unambiguous identifier (`FEAT_<CAT>_<NAME>`), mathematical formula, physical interpretation, engineering unit, input channels, and domain applicability in `data/manifests/feature_registry.csv` and `data/manifests/feature_registry.json`.

---

### 3. Feature Taxonomy & Category Architecture

The feature subsystem organizes engineered metrics into ten specialized categories:

| Category ID | Category Name | Module Path | Primary Physical Focus |
| :--- | :--- | :--- | :--- |
| `STATISTICAL` | Statistical Moments | `ml.features.statistical_features` | Rolling mean, dispersion (std, range, IQR), coefficient of variation, skewness, and kurtosis over causal backward windows ($W \in \{5, 10, 20\}$). |
| `TEMPORAL` | Temporal Dynamics | `ml.features.temporal_features` | First backward differences, physical time derivatives $dx/dt$, causal EMA smoothing, linear trends, and abnormal sensor persistence. |
| `THERMAL` | Thermal Distribution | `ml.features.thermal_features` | Cylinder Head Temperature (CHT) spread ($\max - \min$), Exhaust Gas Temperature (EGT) spread, EGT/CHT ratio, oil-coolant gradient, coolant-ambient temperature lift. |
| `MECHANICAL` | Rotational Dynamics | `ml.features.mechanical_features` | Engine speed stability CV ($\sigma_{\text{rpm}}/\bar{N}$), governor hunting amplitude, angular acceleration $d\omega/dt$, and structural vibration RMS. |
| `PRESSURE` | Pressure Dynamics | `ml.features.pressure_features` | Turbocharger compressor boost ratio ($P_{\text{im}}/P_{\text{amb}}$), manifold pressure stability, lubrication pump delivery index ($P_{\text{oil}} / (N/1000)$). |
| `FUEL` | Fuel Flow & Injection | `ml.features.fuel_features` | Volumetric fuel flow per 1000 RPM ($(\text{L/h}) / (N/1000)$), fuel flow stability, and fuel-to-power delivery ratios. |
| `OPERATING_CONDITION` | Regime Awareness | `ml.features.operating_condition_features` | Flight regime classification, throttle/speed transient detection, and operating-condition conditioned residual deviations. |
| `CROSS_SENSOR` | Cross-Channel Coupling | `ml.features.cross_sensor_features` | Thermodynamic and aerodynamic coupling ratios: MAP vs Throttle, Fuel Flow vs MAP, Vibration vs RPM, and cylinder thermal parity. |
| `SIGNAL_DOMAIN` | Waveform Analysis | `ml.features.signal_features` | Dimensionless waveform factors (RMS, Crest, Shape, Impulse factors) and sampling-bounded Fast Fourier Transform (FFT) spectral metrics ($\ge 10\,\text{Hz}$). |
| `REFERENCE_MODEL` | Physics Observer | `ml.features.reference_model_features` | Digital twin state observer residuals against the certified Austro AE330 Mean Value Engine Model with strict domain firewall protection. |

---

### 4. Mathematical Specifications Summary

#### 4.1 Statistical & Temporal Formulations
- **Causal Rolling Mean:**
  $$\bar{x}[k] = \frac{1}{W}\sum_{i=0}^{W-1} x[k-i]$$
- **Causal Rolling Variance & Dispersion:**
  $$s^2[k] = \frac{1}{W-1}\sum_{i=0}^{W-1}\Big(x[k-i] - \bar{x}[k]\Big)^2, \quad \text{Range}[k] = \max_{0 \le i < W} x[k-i] - \min_{0 \le i < W} x[k-i]$$
- **Rotational Stability Coefficient of Variation:**
  $$\text{CV}_{\text{rpm}}[k] = \frac{s_{\text{rpm}}[k]}{\bar{N}[k] + \epsilon}$$
- **Causal Physical Derivative ($dx/dt$):**
  $$\left.\frac{dx}{dt}\right|_k = \frac{x[k] - x[k-1]}{\max(\Delta t_k, 0.001\,\text{s})}$$

#### 4.2 Aero-Thermal & Thermodynamic Ratios
- **Multi-Cylinder Dispersion Spread:**
  $$\Delta T_{\text{CHT, spread}}[k] = \max_{j \in \{1..4\}} T_{\text{CHT}, j}[k] - \min_{j \in \{1..4\}} T_{\text{CHT}, j}[k]$$
- **EGT to CHT Thermal Ratio:**
  $$\Pi_{\text{egt/cht}}[k] = \frac{T_{\text{egt, avg}}[k]}{T_{\text{cht, avg}}[k] + 273.15}$$
- **Oil-Coolant Thermal Gradient:**
  $$\Delta T_{\text{oil-cool}}[k] = T_{\text{oil}}[k] - T_{\text{coolant}}[k]$$

#### 4.3 Induction, Lubrication & Fuel Indices
- **Turbocharger Boost Ratio:**
  $$\Pi_{\text{boost}}[k] = \frac{P_{\text{im}}[k]}{P_{\text{amb}}[k]}$$
- **Lubrication Pump Delivery Index:**
  $$I_{\text{oil, p}}[k] = \frac{P_{\text{oil}}[k]}{\max(N[k]/1000, 0.5)}$$
- **Fuel Flow Delivery Index:**
  $$I_{\text{fuel, N}}[k] = \frac{\dot{V}_{\text{fuel}}[k]}{\max(N[k]/1000, 0.5)}$$

#### 4.4 Reference Observer Residuals
- **Digital Twin State Residual:**
  $$r_x[k] = x_{\text{measured}}[k] - \hat{x}_{\text{AE330}}\big(\theta_{\text{th}}[k], N[k], h[k], T_{\text{amb}}[k]\big)$$

---

### 5. Manifest & Traceability Links

All generated engineering artifacts and datasets are catalogued and accessible via the following files:
- Semantic Feature Mapping: [semantic_feature_mapping.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/semantic_feature_mapping.csv)
- Feature Registry (CSV): [feature_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/feature_registry.csv)
- Feature Registry (JSON): [feature_registry.json](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/feature_registry.json)
- Feature Quality Report: [feature_quality_report.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/feature_quality_report.csv)
- Feature Selection Candidates: [feature_selection_candidates.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/feature_selection_candidates.csv)
- Model Dataset Registry: [model_dataset_registry.csv](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/data/manifests/model_dataset_registry.csv)
