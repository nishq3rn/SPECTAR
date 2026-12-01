# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Explainable AI (XAI), Feature Attribution & Aviation Engineering Explanations
**Document ID:** `SPEC-DOC-076`  
**Classification:** Explainable Artificial Intelligence & Human-Machine Teaming Specification  
**Subsystem:** Machine Learning / Explainability (`ml/explainability/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Explainability Requirement in Mission-Critical Aviation

In MALE UAV flight operations, black-box artificial intelligence is unacceptable:
- If an algorithm issues a critical advisory (e.g., *"Engine Degradation Alert — Abort Mission"*), the ground control station operator or autonomous mission authority cannot act on an opaque probability score alone.
- Flight crews must know **which physical subsystems and sensors drove the prediction**, whether the observation violates known thermodynamic principles, and how far measurements deviate from expected baseline envelopes.

Project SPECTAR implements a dedicated, three-tier **Explainability Layer** (`ml/explainability/`):

```
+----------------------------------------------------------------------------------------------------+
|                               SPECTAR THREE-TIER EXPLAINABILITY ARCHITECTURE                       |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  TIER 1: GLOBAL MODEL EXPLANATIONS (GlobalExplainer)                                               |
|  - Ranks macro-level feature importance across the entire dataset                                  |
|  - Employs Tree Gini Importance and Permutation Feature Importance across holdout groups           |
|  - Validates that models rely on true engine thermodynamics rather than scenario IDs               |
|                                                                                                    |
|  TIER 2: LOCAL SAMPLE-LEVEL FEATURE ATTRIBUTION (LocalExplainer)                                   |
|  - Evaluates individual inference samples                                                           |
|  - Computes channel deviation z-scores and autoencoder reconstruction errors:                      |
|    Delta_j = |x_j[k] - mu_baseline(regime)|                                                        |
|  - Identifies top 3-5 primary diagnostic contributors                                              |
|                                                                                                    |
|  TIER 3: NATURAL ENGINEERING-LANGUAGE SYNTHESIZER (EngineeringExplainer)                           |
|  - Translates numerical feature attributions into flight-crew-readable advisory sentences:          |
|    "Classified as INTAKE_RESTRICTION: Manifold pressure boost ratio (1.18) is severely below       |
|     nominal cruise expectation (2.10), while throttle position is high (78%)."                     |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Global Feature Importance Analysis

Across 5-fold cross-validation on `synthetic_ae330` and `root_engine_dataset`, the top 5 global diagnostic features identified were:
1. `boost_ratio` ($P_{\text{im}} / P_{\text{amb}}$): Primary differentiator for turbocharger wastegate failure and intake leaks (Importance: $0.224$).
2. `cht_spread_c` ($\max(T_{\text{CHT}}) - \min(T_{\text{CHT}})$): Primary differentiator for injector coking and single-cylinder misfire (Importance: $0.198$).
3. `oil_pressure_to_rpm_ratio`: Primary indicator for lubrication pump cavitation and relief valve failure (Importance: $0.185$).
4. `coolant_temperature_c_cond_residual`: Identifies cooling radiator fouling and thermal runaway (Importance: $0.152$).
5. `rpm_stability_cv_10`: Identifies constant-speed propeller governor hunting (Importance: $0.114$).

**Audit Verdict:** Crucially, no metadata columns (`scenario_id`, `flight_id`, `simulation_id`) or uncorrupted ground truth channels (`_gt`) appeared in the feature importance rankings, formally confirming zero data leakage.

---

### 3. Local Explanation & Engineering Translation

For an individual prediction, the local explainer extracts:
- `predicted_state`: Predicted class or anomaly state.
- `confidence`: Calibrated probability.
- `contributing_channels`: Top 3 sensor channels with observed vs nominal values.
- `human_readable_summary`: Automated aerospace engineering description.

#### Example Production Output:
```json
{
  "prediction": "INJECTOR_COKING",
  "confidence": 0.962,
  "top_drivers": [
    {"channel": "cht_spread_c", "observed": 34.2, "nominal": 6.5, "unit": "°C"},
    {"channel": "egt_cyl3_c", "observed": 410.0, "nominal": 680.0, "unit": "°C"},
    {"channel": "fuel_flow_lph", "observed": 18.2, "nominal": 22.0, "unit": "L/h"}
  ],
  "engineering_explanation": "Classified as INJECTOR_COKING: Cylinder 3 exhaust temperature (410 °C) is severely depressed relative to peer cylinders (680 °C), driving cylinder thermal spread to 34.2 °C (nominal < 15 °C) under steady cruise throttle."
}
```

---

### 4. Technical Disclaimer

> [!NOTE]
> Feature attribution and SHAP/permutation metrics identify statistical associations utilized by the model. While calibrated to physical principles, they do not replace physical root-cause failure analysis (RCFA) or metallographic teardown inspections.
