# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Physics-Based Observer Residuals & Domain Mismatch Protection
**Document ID:** `SPEC-DOC-059`  
**Classification:** Digital Twin Observer & Cross-Domain Firewall Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/reference_model_features.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Digital Twin Observer Architecture

In an advanced aero-piston digital twin, the AI model does not inspect raw sensor signals in isolation. Instead, it operates on the **discrepancy vector** between live physical observations and a certified Mean Value Engine Model (MVEM) running in parallel as a state observer:

```
+----------------------------------------------------------------------------------------------------+
|                               DIGITAL TWIN OBSERVER RESIDUAL ARCHITECTURE                          |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  Exogenous Flight Controls & Atmosphere:                                                            |
|  [Throttle Command, Altitude, OAT, Ambient Pressure]                                               |
|             |                                                                                      |
|             +---------------------------------------+                                              |
|             |                                       |                                              |
|             v                                       v                                              |
|    +--------------------+                 +--------------------+                                   |
|    | REAL PROPULSION    |                 | AUSTRO AE330 MVEM  |                                   |
|    | PLANT (Or Sim)     |                 | DIGITAL OBSERVER   |                                   |
|    | Physical Engine    |                 | First-Principles   |                                   |
|    +--------------------+                 +--------------------+                                   |
|             |                                       |                                              |
|             v Measured States                       v Predicted States                             |
|    {N, MAP, Fuel, OilP}                   {N_hat, MAP_hat, Fuel_hat, OilP_hat}                     |
|             |                                       |                                              |
|             +-------------------+   +---------------+                                              |
|                                 |   |                                                              |
|                                 v   v                                                              |
|                         +-------------------+                                                      |
|                         | OBSERVER SUBTRACT |                                                      |
|                         | r = y - y_hat     |                                                      |
|                         +-------------------+                                                      |
|                                   |                                                                |
|                                   v                                                                |
|                         [ Residual Feature Vector ]                                                |
|                         { r_rpm, r_map, r_fuel, r_oil_p }                                          |
|                                   |                                                                |
|                                   v                                                                |
|                         Downstream AI Models                                                       |
|                         (Anomaly Detection, Fault Diagnosis)                                       |
+----------------------------------------------------------------------------------------------------+
```

Under nominal engine health, physical observations track digital twin predictions, yielding near-zero residuals ($r \approx 0$). Developing faults (e.g., injector clogging, intake restriction, cooling degradation) cause physical observations to diverge from the observer model, creating structured residual patterns that pinpoint the degraded component.

---

### 2. Observer Residual Formulations

The `ReferenceModelFeatureExtractor` computes four primary thermodynamic and hydraulic residuals:

#### 2.1 Crankshaft Speed Observer Residual
$$\Delta N_{\text{residual}}[k] = N_{\text{measured}}[k] - \hat{N}_{\text{AE330}}\big(\theta_{\text{th}}[k], \rho_{\text{air}}[k]\big)$$
Governor tracking failure or propeller pitch mechanical jamming produces persistent non-zero speed residuals.

#### 2.2 Manifold Air Pressure (MAP) Observer Residual
$$\Delta P_{\text{map, residual}}[k] = P_{\text{map, measured}}[k] - \hat{P}_{\text{map, AE330}}\big(\theta_{\text{th}}[k], N[k], P_{\text{amb}}[k]\big)$$
Intake air filter blockage or turbocharger intercooler hose leaks cause physical boost to fall below model expectation ($\Delta P_{\text{map}} \ll 0$).

#### 2.3 Fuel Flow Injection Residual
$$\Delta \dot{m}_{f, \text{residual}}[k] = \dot{m}_{f, \text{measured}}[k] - \hat{\dot{m}}_{f, \text{AE330}}\big(\theta_{\text{th}}[k], N[k], P_{\text{map}}[k]\big)$$
High-pressure common-rail rail pressure loss or injector tip fouling causes severe negative fuel flow residuals under high throttle demand.

#### 2.4 Lubrication Gallery Pressure Residual
$$\Delta P_{\text{oil, residual}}[k] = P_{\text{oil, measured}}[k] - \hat{P}_{\text{oil, AE330}}\big(N[k], T_{\text{oil}}[k]\big)$$
Oil pump mechanical wear, oil dilution, or relief valve failure causes physical gallery pressure to collapse relative to the Hagen-Poiseuille hydraulic model.

---

### 3. Strict Domain Mismatch Protection (Domain Firewall)

#### 3.1 The Risk of Cross-Domain Contamination
A critical vulnerability in multi-dataset predictive maintenance is the naive application of an aircraft engine model to non-aircraft or non-piston datasets:
- Evaluating Austro AE330 equations on a heavy marine engine (`marine_engine`) that consumes $150\,\text{L/h}$ at $600\,\text{RPM}$ causes the observer to output massive fictitious errors, corrupting model training.
- Evaluating AE330 equations on electric UAV telemetry (`alfa_electric_uav`) or turbofan data (`nasa_cmapss`) is physically invalid.

#### 3.2 The Domain Firewall Contract
The `ReferenceModelFeatureExtractor` implements a rigid domain whitelist:
```python
COMPATIBLE_DOMAINS = {
    "synthetic_ae330",
    "root_engine_dataset",
    "ngafid_fleet",
    "SYNTHETIC_PISTON_ENGINE_MEASUREMENTS",
    "SYNTHETIC_FAULT_SCENARIOS",
}
```

When an incompatible dataset is processed:
1. The domain compatibility indicator is set to `is_reference_model_compatible = 0`.
2. All observer residual columns are populated with exact $0.0$ values.
3. The pipeline continues execution without raising runtime exceptions or injecting distorted physics artifacts into the feature space.

---

### 4. Verification & Testing

The domain firewall was verified in `test_reference_model_domain_firewall`:
- Compatible aero-piston synthetic data produced valid non-zero residuals and `is_reference_model_compatible == 1`.
- Incompatible marine propulsion data triggered the firewall, producing `is_reference_model_compatible == 0` and zero-filled residual arrays.
