# PROJECT SPECTAR — SPEC-DOC-095
## Model Uncertainty Quantification, Error Propagation, and Validity Assessment Specification
**Document ID:** SPEC-DOC-095  
**Phase:** 7 (Physics-Based Aero-Piston Engine Modelling & Digital Twin Core)  
**Status:** Approved / Implemented  
**Classification:** Computational Uncertainty & Sensor Error Propagation Specification  
**Reference Engine:** Austro Engine AE330 / E4P (EASA TCDS E.200)

---

### 1. Overview and Trustworthiness Mandate

A digital twin that reports a single deterministic point estimate without an accompanying uncertainty band creates false confidence in safety-critical aerospace operations. In MALE UAV operations, sensor measurement noise, telemetry transmission jitter, atmospheric turbulence, and parameter estimation tolerances all propagate into the derived engine health state.

`SPEC-DOC-095` documents the first-order error propagation, $95\%$ confidence interval computation, and discrete validity state machine implemented in [uncertainty_model.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/uncertainty/uncertainty_model.py) and [validity_assessment.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/uncertainty/validity_assessment.py).

---

### 2. Sensor Measurement Noise Variances ($\sigma_i^2$)

Certified aviation sensor tolerances derived from DO-160 environmental qualification and FAA/EASA engine sensor standards:

| Telemetry Channel | Physical Sensor Type | Sensor Standard Deviation ($\sigma_s$) | Variance ($\sigma_s^2$) |
| :--- | :--- | :--- | :--- |
| **Engine Speed** | Hall-effect magnetic pickup | $5.0\,\text{RPM}$ | $25.0\,\text{RPM}^2$ |
| **Manifold Pressure** | Piezoresistive absolute MAP sensor | $0.020\,\text{bar}$ | $0.0004\,\text{bar}^2$ |
| **Coolant Temp** | PT1000 / NTC thermistor | $1.00\,^\circ\text{C}$ | $1.00\,(^\circ\text{C})^2$ |
| **Oil Temp** | NTC thermistor in oil gallery | $1.50\,^\circ\text{C}$ | $2.25\,(^\circ\text{C})^2$ |
| **CHT** | K-type thermocouple spark plug ring | $3.00\,^\circ\text{C}$ | $9.00\,(^\circ\text{C})^2$ |
| **EGT** | Inconel-sheathed K-type thermocouple | $10.00\,^\circ\text{C}$ | $100.0\,(^\circ\text{C})^2$ |
| **Oil Pressure** | Strain-gauge pressure transducer | $0.10\,\text{bar}$ | $0.010\,\text{bar}^2$ |
| **Fuel Flow** | Turbine / ultrasonic flowmeter | $0.50\,\text{L/h}$ | $0.250\,(\text{L/h})^2$ |

---

### 3. First-Order Error Propagation (Brake Power Example)

Brake shaft power is derived from indicated torque and rotational speed:
$$P = T \cdot \omega = T \cdot \frac{2\pi N}{60}$$

Assuming un-correlated input errors between torque estimation and speed measurement, first-order Taylor expansion yields:

$$\sigma_P^2 = \left(\frac{\partial P}{\partial T}\right)^2 \sigma_T^2 + \left(\frac{\partial P}{\partial N}\right)^2 \sigma_N^2 = \omega^2 \sigma_T^2 + \left(\frac{2\pi T}{60}\right)^2 \sigma_N^2$$

The $95\%$ confidence interval (2-sigma envelope) reported to downstream AI and flight operations:
$$\text{CI}_{95\%} = \left[P - 1.96 \cdot \sigma_P, \; P + 1.96 \cdot \sigma_P\right]$$

---

### 4. Digital Twin Validity State Machine

The digital twin transitions through five operational validity states depending on flight regime, environmental extremes, and constraint violation severity:

```
  +-------------------------------------------------------------+
  |                        COLD_STATIC                          |
  |     (Engine shutdown / pre-flight walkaround, RPM = 0)      |
  +-------------------------------------------------------------+
                                 |
                          (Engine Cranking)
                                 v
  +-------------------------------------------------------------+
  |                       VALID_NOMINAL                         |
  | (RPM in flight range, altitudes <= 5500m, no constraints)  |
  +-------------------------------------------------------------+
               |                               |
       (Limit Exceeded)               (Extreme Altitude)
               v                               v
  +----------------------------+  +----------------------------+
  |       WARNING_DEGRADED     |  |       OUT_OF_ENVELOPE      |
  | (EASA operational warning, |  | (Altitude > 5,500m or      |
  |  residuals elevated)       |  |  T_amb < -40 C)            |
  +----------------------------+  +----------------------------+
               \                               /
                \                             /
              (Mathematical or Sensor Failure)
                              v
  +-------------------------------------------------------------+
  |                      INVALID_CRITICAL                       |
  | (Negative pressures/temperatures, sensor dropouts, NaN)    |
  +-------------------------------------------------------------+
```

When in `INVALID_CRITICAL` or `OUT_OF_ENVELOPE`, digital twin outputs are flagged untrustworthy (`is_valid = False`), preventing corrupted state estimates from triggering erroneous mission aborts.
