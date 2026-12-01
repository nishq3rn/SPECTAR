# PROJECT SPECTAR — SPEC-DOC-091
## Expected Behaviour Baseline Maps, Innovation Residuals, and Anomaly Thresholds Specification
**Document ID:** SPEC-DOC-091  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Aerospace Prognostics & Health Monitoring Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Diagnostic Philosophy

In the Project SPECTAR hybrid digital twin architecture, the physics model serves as a high-fidelity reference observer. Rather than feeding raw uncalibrated sensor values directly into black-box ML classifiers, the system computes the difference between observed flight telemetry and the expected physical response of a healthy engine:

$$r_i(t) = y_{\text{obs},i}(t) - y_{\text{exp},i}(t)$$

where:
- $y_{\text{obs},i}(t)$ is the incoming sensor channel at time $t$.
- $y_{\text{exp},i}(t)$ is the deterministic expected value predicted by the physical baseline model under identical throttle and atmospheric conditions.
- $r_i(t)$ is the innovation residual. Under nominal conditions, $r_i(t) \sim \mathcal{N}(0, \sigma_i^2)$. Non-zero bias or variance growth signifies progressive mechanical, thermodynamic, or sensor faults.

`SPEC-DOC-091` specifies the baseline maps, variance normalization, and warning thresholds implemented in [expected_behaviour.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/expected_behaviour.py) and [residual_engine.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/residual_engine.py).

---

### 2. Physical Residual Channels, Sensor Sigmas, and Warning Thresholds

The table below catalogs the 8 core residual channels evaluated at each telemetry frame:

| Residual Channel | Observable Key | Nominal Standard Deviation $\sigma_r$ | Warning Threshold ($\Delta_{\text{warn}}$) | Physical Fault Indication When $r_i > \Delta_{\text{warn}}$ |
| :--- | :--- | :--- | :--- | :--- |
| **Engine Speed** | `engine_speed_rpm` | $35.0\,\text{RPM}$ | $120.0\,\text{RPM}$ | Propeller governor hunting, fuel delivery stutter |
| **Manifold Pressure** | `manifold_pressure_bar` | $0.05\,\text{bar}$ | $0.18\,\text{bar}$ | Turbocharger boost leak, VGT vane sticking |
| **Fuel Flow** | `fuel_flow_lph` | $0.85\,\text{L/h}$ | $2.50\,\text{L/h}$ | Common-rail injector leakage, fuel rail pressure deviation |
| **Coolant Temp** | `coolant_temperature_c` | $2.5\,^\circ\text{C}$ | $10.0\,^\circ\text{C}$ | Thermostat stuck closed/open, radiator fouling |
| **Oil Temp** | `oil_temperature_c` | $3.0\,^\circ\text{C}$ | $12.0\,^\circ\text{C}$ | Oil cooler bypass valve failure, oil breakdown |
| **Cylinder Head Temp**| `cylinder_head_temperature_c` | $5.0\,^\circ\text{C}$ | $20.0\,^\circ\text{C}$ | Localized hot spot, cooling jacket air pocket, knock |
| **Exhaust Gas Temp** | `exhaust_gas_temperature_c` | $18.0\,^\circ\text{C}$ | $60.0\,^\circ\text{C}$ | Late fuel injection, nozzle clogging, turbo over-temp |
| **Oil Pressure** | `oil_pressure_bar` | $0.25\,\text{bar}$ | $0.60\,\text{bar}$ | Relief valve malfunction, bearing clearance wear |

---

### 3. Normalized Z-Score Residual Formulation

To enable multi-channel aggregation across disparate engineering units (bars, degrees Celsius, liters per hour), each physical residual is normalized into a dimensionless Z-statistic:

$$z_i(t) = \frac{r_i(t)}{\sigma_{r,i}} = \frac{y_{\text{obs},i}(t) - y_{\text{exp},i}(t)}{\sigma_{r,i}}$$

- **Nominal Healthy Envelope:** $|z_i| \le 2.0$ ($95.4\%$ confidence boundary).
- **Advisory Marginal Envelope:** $2.0 < |z_i| \le 3.0$ (early drift detection).
- **Critical Anomaly Trigger:** $|z_i| > 3.0$ ($99.7\%$ deviation from physics model).

---

### 4. Aggregate Engine Physical Health Index ($H_{\text{eng}}$)

The digital twin summarizes multi-channel residual vectors into an aggregate health score $H_{\text{eng}} \in [0.0, 100.0]$:

$$H_{\text{eng}}(t) = \max\left(0.0, 100.0 - \sum_{i=1}^M w_i \cdot \min\left(100.0, \max(0.0, |z_i| - 2.0)^{1.2} \cdot 10.0\right)\right)$$

where weights $w_i$ reflect failure criticality under EASA airworthiness directives:
- Oil Pressure: $w = 0.25$ (bearing lubrication loss leads to engine seizure in $< 90\,\text{seconds}$)
- Cylinder Head Temperature: $w = 0.15$
- Coolant Temperature: $w = 0.10$
- Manifold Pressure: $w = 0.20$
- Engine Speed: $w = 0.15$
- Exhaust Gas Temperature: $w = 0.10$
- Fuel Flow: $w = 0.05$
- Sum of weights $\sum w_i = 1.00$.

When all channels operate within $|z_i| \le 2.0$, $H_{\text{eng}} = 100.0$.
