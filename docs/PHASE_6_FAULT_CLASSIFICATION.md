# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Fault Classification Models, Class Imbalance Handling & Diagnostic Trees
**Document ID:** `SPEC-DOC-070`  
**Classification:** Supervised Machine Learning & Fault Diagnosis Specification  
**Subsystem:** Machine Learning / Fault Classification (`ml/fault_classification/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Diagnostic Architecture & Taxonomy

When an engine anomaly is confirmed, the system must identify the specific root-cause component and failure mechanism to enable flight crews and autonomous mission commanders to execute the correct Emergency Checklist / Contingency Procedure (e.g., FADEC ECU reset, divert to nearest airfield, or power reduction).

In Project SPECTAR, fault classification operates on the verified aero-piston diagnostic taxonomy:

| Target Fault Class | Underlying Physical Degradation | Diagnostic Signature Channels | POH / FADEC Emergency Action |
| :--- | :--- | :--- | :--- |
| `NOMINAL` | Pristine powerplant health across all flight regimes. | Baseline observer residuals $\approx 0$. | Normal Mission Continuation |
| `INTAKE_RESTRICTION` | Air induction filter clogging, intercooler hose leak, or wastegate malfunction. | Severe drop in boost ratio ($P_{\text{im}}/P_{\text{amb}}$), negative MAP residual ($\Delta P_{\text{map}} \ll 0$). | Maintain altitude, monitor power reserve, prepare descent |
| `INJECTOR_COKING` | High-pressure common-rail fuel injector nozzle deposit buildup on specific cylinder. | Elevated cylinder EGT/CHT dispersion spread, single cylinder EGT drop, fuel flow deficit. | Reduce throttle to continuous rating, avoid climb |
| `RADIATOR_FOULING` | Coolant heat exchanger blockage, coolant air duct debris, or pump impeller wear. | Sustained positive coolant temperature trend ($+dx/dt$), oil-coolant gradient collapse. | Maximize airspeed, open cowl flaps, plan precautionary landing |
| `OIL_PRESSURE_LOSS` | Lubrication pump volumetric loss, relief valve stuck open, or oil line rupture. | Oil delivery index ($P_{\text{oil}} / (N/1000)$) collapse below $2.0\,\text{bar/kRPM}$. | **CRITICAL:** Reduce power immediately, execute forced landing |
| `PROPELLER_GOVERNOR_HUNTING`| Electro-hydraulic constant-speed propeller governor stiction or servo valve cavitation. | High engine speed coefficient of variation ($\text{CV}_{\text{rpm}} > 2.5\%$), periodic hunting amplitude $> 100\,\text{RPM}$. | Set fixed throttle, avoid governor resonant RPM bands |
| `SENSOR_MEASUREMENT_FAULT` | Thermocouple calibration drift or transducer noise burst without plant loss. | Localized transducer deviation with normal cross-sensor balance and zero observer discrepancy on other cylinders. | Switch to secondary FADEC sensor channel, log advisory |

---

### 2. Model Hierarchy & Baseline Progression

```
+----------------------------------------------------------------------------------------------------+
|                              SPECTAR FAULT CLASSIFICATION PORTFOLIO                                |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  [ BASELINE 1: Multinomial Logistic Regression (SpectarLogisticRegression) ]                       |
|  - Linear decision hyperplanes with L2 regularization (Ridge) and balanced class weights           |
|  - Provides transparent, convex optimization baseline with zero risk of overfitting               |
|                                                                                                    |
|  [ BASELINE 2: Interpretable Decision Tree (SpectarDecisionTree) ]                                 |
|  - Shallow tree (max_depth=6) mirroring aerospace Fault Tree Analysis (FTA)                        |
|  - Directly exportable to deterministic if-then avionics rules                                     |
|                                                                                                    |
|  [ ADVANCED 1: Random Forest Ensemble (SpectarRandomForestClassifier) ]                            |
|  - 100 decorrelated decision trees with balanced bootstrap bagging and Out-of-Bag (OOB) scoring     |
|  - Highly robust to non-linear thermodynamic interactions and feature correlations                  |
|                                                                                                    |
|  [ ADVANCED 2: Histogram Gradient Boosted Trees (SpectarGradientBoostingClassifier) ]              |
|  - Sequential gradient-boosted decision trees using histogram binning (native LightGBM-style)      |
|  - Superior multi-class separation speed and automatic handling of missing values                  |
|                                                                                                    |
|  [ ADVANCED 3: Deep Multi-Layer Perceptron (SpectarMLPClassifier) ]                               |
|  - 3-layer neural architecture (128 -> 64 -> 32 -> classes) with ReLU activations and Adam       |
|  - Evaluates non-linear latent representations across high-dimensional cross-sensor feature spaces |
+----------------------------------------------------------------------------------------------------+
```

---

### 3. Class Imbalance Mitigation Strategy

In operational flight data, nominal flight hours heavily outnumber fault instances. Evaluating raw accuracy on imbalanced datasets produces a naive model that predicts `NOMINAL` for all samples.

SPECTAR enforces three imbalance mitigations (`ml/fault_classification/class_imbalance.py`):
1. **Inverse Class Weighting:** Loss functions are weighted inversely proportional to class frequencies:
   $$w_c = \frac{N_{\text{total}}}{K \cdot N_c}$$
   ensuring that misclassifying a rare critical failure (such as `OIL_PRESSURE_LOSS`) incurs a high penalty.
2. **Stratified Group-Aware Splitting:** Partitions preserve class proportions within each independent scenario/flight group, preventing entire classes from being missing from training folds.
3. **Balanced Evaluation Metrics:** Model selection is driven by **Macro F1-Score** and **Balanced Accuracy**, giving equal weight to every fault mode regardless of sample count.

---

### 4. Output Contract

The classification output returns:
- `predicted_class`: Canonical string identifier.
- `class_probabilities`: Calibrated probability distribution across all 7 supported classes.
- `top_diagnostic_drivers`: Key feature contributions that led to the classification.
- `confidence`: Maximum class probability, flagged with `confidence_status` (`HIGH`, `MEDIUM`, `LOW`).
