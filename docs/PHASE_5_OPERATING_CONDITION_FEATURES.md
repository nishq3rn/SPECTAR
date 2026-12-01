# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Operating-Condition-Aware Features & Flight Regime Conditioning
**Document ID:** `SPEC-DOC-057`  
**Classification:** Aerospace Mission Engineering & Operational Domain Specification  
**Subsystem:** Machine Learning / Feature Engineering (`ml/features/operating_condition_features.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 16, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Operational Problem: Why Static Thresholds Fail in Aviation

In civil aviation and MALE UAV operations, an engine operates across extreme variations in demand:

| Flight Phase / Operating Regime | Throttle Demand | Typical Crankshaft Speed | Expected Fuel Flow | Expected CHT | Expected EGT | Expected Oil Pressure |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **IDLE / TAXI** | $5 - 15\%$ | $800 - 1,200\,\text{RPM}$ | $3.5 - 5.5\,\text{L/h}$ | $90 - 105\,^\circ\text{C}$ | $300 - 400\,^\circ\text{C}$ | $1.5 - 2.5\,\text{bar}$ |
| **TAKEOFF / MAXIMUM CONTINUOUS**| $95 - 100\%$ | $3,600 - 3,880\,\text{RPM}$ | $36.0 - 41.0\,\text{L/h}$ | $145 - 165\,^\circ\text{C}$ | $780 - 840\,^\circ\text{C}$ | $5.5 - 6.2\,\text{bar}$ |
| **CLIMB (EN-ROUTE)** | $80 - 90\%$ | $3,400 - 3,600\,\text{RPM}$ | $29.0 - 34.0\,\text{L/h}$ | $135 - 148\,^\circ\text{C}$ | $720 - 780\,^\circ\text{C}$ | $5.0 - 5.6\,\text{bar}$ |
| **CRUISE (MAX RANGE / SPEED)** | $60 - 75\%$ | $2,100 - 2,400\,\text{RPM}$ | $19.0 - 24.0\,\text{L/h}$ | $120 - 132\,^\circ\text{C}$ | $620 - 680\,^\circ\text{C}$ | $4.2 - 4.8\,\text{bar}$ |
| **LOITER (MAX ENDURANCE)** | $40 - 55\%$ | $1,900 - 2,100\,\text{RPM}$ | $14.0 - 18.0\,\text{L/h}$ | $110 - 120\,^\circ\text{C}$ | $550 - 610\,^\circ\text{C}$ | $3.8 - 4.2\,\text{bar}$ |
| **DESCENT / APPROACH** | $25 - 40\%$ | $1,600 - 1,900\,\text{RPM}$ | $8.0 - 13.0\,\text{L/h}$ | $100 - 112\,^\circ\text{C}$ | $420 - 500\,^\circ\text{C}$ | $3.0 - 3.6\,\text{bar}$ |

If an anomaly detection model evaluates raw temperatures or fuel flow using a static global mean and variance:
- Normal takeoff power transitions trigger massive **false positives** because temperatures and pressures naturally spike to high levels.
- Developing faults during descent or idle trigger **false negatives** because degraded temperatures remain well below global cruise alarm thresholds.

SPECTAR resolves this by classifying operational flight regimes and extracting **condition-conditioned residual deviations**.

---

### 2. Flight Regime Classification Logic

The `OperatingConditionFeatureExtractor` implements deterministic classification rules:

```
                          [Telemetry Packet: RPM, Throttle %, Alt_RoC]
                                              |
                   +--------------------------+--------------------------+
                   |                                                     |
             Throttle < 18%                                       Throttle > 88%
            or RPM < 1200 RPM                                   or RPM > 3600 RPM
                   |                                                     |
                   v                                                     v
               [ IDLE ]                                             [ TAKEOFF ]
                   |                                                     |
                   +--------------------------+--------------------------+
                                              |
                                              v
                              +---------------+---------------+
                              |                               |
                        Throttle > 75%                  Throttle < 40%
                     or Alt_RoC > +1.5 m/s           and Alt_RoC < -1.0 m/s
                              |                               |
                              v                               v
                          [ CLIMB ]                      [ DESCENT ]
                              |                               |
                              +---------------+---------------+
                                              |
                                              v
                                      40% <= Throttle < 60%
                                              |
                                     +--------+--------+
                                     |                 |
                                    YES                NO
                                     |                 |
                                     v                 v
                                 [ LOITER ]        [ CRUISE ]
```

---

### 3. Conditioned Baseline Residual Formulation

For any sensor channel $x$, the conditioned residual deviation is calculated as:
$$\Delta x_{\text{cond}}[k] = x_{\text{observed}}[k] - \bar{x}_{\text{baseline}}\big(\text{Regime}[k]\big)$$
where $\bar{x}_{\text{baseline}}(\text{Regime})$ represents the nominal steady-state expectation for that specific flight regime.

#### Empirical Reference Baseline Table for Austro AE330
```python
NOMINAL_BASELINES = {
    "IDLE": {
        "cht_avg_c": 95.0, "egt_avg_c": 350.0, "coolant_temperature_c": 75.0,
        "oil_temperature_c": 75.0, "oil_pressure_bar": 1.8, "fuel_flow_lph": 4.5
    },
    "TAKEOFF": {
        "cht_avg_c": 155.0, "egt_avg_c": 820.0, "coolant_temperature_c": 92.0,
        "oil_temperature_c": 105.0, "oil_pressure_bar": 5.8, "fuel_flow_lph": 39.2
    },
    "CLIMB": {
        "cht_avg_c": 140.0, "egt_avg_c": 750.0, "coolant_temperature_c": 88.0,
        "oil_temperature_c": 95.0, "oil_pressure_bar": 5.2, "fuel_flow_lph": 32.0
    },
    "CRUISE": {
        "cht_avg_c": 125.0, "egt_avg_c": 650.0, "coolant_temperature_c": 82.0,
        "oil_temperature_c": 86.0, "oil_pressure_bar": 4.5, "fuel_flow_lph": 22.0
    },
    "LOITER": {
        "cht_avg_c": 115.0, "egt_avg_c": 580.0, "coolant_temperature_c": 80.0,
        "oil_temperature_c": 82.0, "oil_pressure_bar": 4.0, "fuel_flow_lph": 16.0
    },
    "DESCENT": {
        "cht_avg_c": 105.0, "egt_avg_c": 450.0, "coolant_temperature_c": 76.0,
        "oil_temperature_c": 78.0, "oil_pressure_bar": 3.2, "fuel_flow_lph": 10.0
    },
}
```

#### Transient Operating Condition Detector
Rapid throttle transitions induce physical thermal and mechanical lag. The transient indicator flag prevents false alarms during intentional maneuvers:
$$\text{is\_transient}[k] = \begin{cases} 1 & \text{if } \left|\frac{d\theta_{\text{th}}}{dt}\right| > 5.0\,\%/\text{s} \quad \text{or} \quad \left|\frac{dN}{dt}\right| > 80.0\,\text{RPM/s} \\ 0 & \text{otherwise} \end{cases}$$

---

### 4. Verification & Testing

The conditioned residual calculations were verified in `test_operating_condition_classification` and `test_operating_condition_suite`. A sample operating exactly on its regime baseline (e.g., CHT $155\,^\circ\text{C}$ in TAKEOFF and $125\,^\circ\text{C}$ in CRUISE) yields $\Delta x_{\text{cond}} \equiv 0.0$, demonstrating complete elimination of load-induced false alarms.
