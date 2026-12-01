# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Sensor-Fault Detection, Transducer vs Plant Disambiguation & Parity Checks
**Document ID:** `SPEC-DOC-071`  
**Classification:** Avionics Instrumentation & Sensor Diagnostics Specification  
**Subsystem:** Machine Learning / Sensor Fault Detection (`ml/sensor_fault_detection/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. The Disambiguation Dilemma in UAV Operations

A primary hazard in automated UAV health monitoring is the **false engine shutdown caused by sensor failure**:
- If an exhaust gas temperature (EGT) thermocouple probe develops an electrical open circuit or calibration drift, the reading may jump to $950\,^\circ\text{C}$.
- A naive threshold alarm alerts: *"Excessive EGT — Engine Failure Imminent!"*
- If the autonomous flight control computer or remote pilot reacts by cutting power to an engine that is actually mechanically healthy, the UAV is placed in an unrecoverable forced landing or ditching scenario.

Conversely, if an actual fuel injector clogs, genuine combustion starvation occurs. 

The **SPECTAR Sensor Disambiguation Architecture** distinguishes whether an anomalous reading represents an **Instrumentation/Sensor Failure** or an actual **Engine Plant Mechanical/Thermodynamic Degradation**.

```
+----------------------------------------------------------------------------------------------------+
|                             SENSOR VS PLANT DISAMBIGUATION ARCHITECTURE                            |
+----------------------------------------------------------------------------------------------------+
|                                                                                                    |
|  Incoming Telemetry Vector (Thermal, Mechanical, Pressure, Fuel, Observer Residuals)               |
|                                    |                                                               |
|                                    v                                                               |
|  STAGE 1: RULE-BASED TRANSDUCER PLAUSIBILITY SCREENING (RuleBasedSensorDetector)                   |
|  - Out-of-Range Bounds (e.g., CHT < -40 °C or > 300 °C)                                            |
|  - Rate-of-Change Implausibility (|dx/dt| > 50 °C/s violates metal thermal inertia)                |
|  - Transducer Freezing / Persistence (dx = 0 for > 30 consecutive samples)                         |
|  - ADC Saturation & Communication Dropouts                                                         |
|                                    |                                                               |
|                                    v                                                               |
|  STAGE 2: MULTI-CHANNEL PARITY & RESIDUAL OBSERVER ARBITRATION (SensorDiagnostics)               |
|                                    |                                                               |
|         +--------------------------+--------------------------+                                    |
|         |                                                     |                                    |
|         v                                                     v                                    |
|  [ SENSOR FAULT SIGNATURE ]                         [ PHYSICAL PLANT DEGRADATION ]                 |
|  - Single isolated sensor reading deviates          - Coupled multi-channel divergence             |
|  - Adjacent cylinder probes remain normal           - Engine brake power / fuel flow drops         |
|  - Observer residual present ONLY on that probe     - Multiple observer residuals spike            |
|  - Engine shaft power & coolant normal              - Oil & coolant temperatures track deviation   |
|         |                                                     |                                    |
|         v                                                     v                                    |
|  Outcome: "SENSOR_FAULT" (Switch to Redundant)      Outcome: "PHYSICAL_PLANT_FAULT" (POH Action)   |
|                                    |                                                               |
|                                    v                                                               |
|  STAGE 3: SUPERVISED DISAMBIGUATION CLASSIFIER (SpectarSensorDisambiguationClassifier)             |
|  - Evaluates Task 3 model-ready dataset: NOMINAL vs PHYSICAL_PLANT_FAULT vs SENSOR_FAULT          |
+----------------------------------------------------------------------------------------------------+
```

---

### 2. Transducer Plausibility Screening Rules

The `RuleBasedSensorDetector` implements four deterministic checks:

#### 2.1 Physical Rate-of-Change Bound
The thermal inertia of the Austro AE330 cast aluminum-silicon cylinder head ($m_{\text{head}} \approx 18\,\text{kg}, C_p \approx 900\,\text{J/(kg}\cdot\text{K)}$) strictly limits the maximum possible physical temperature rate of change:
$$\left|\left.\frac{dT_{\text{CHT}}}{dt}\right|_{\text{physical}}\right| \le 12.0\,^\circ\text{C/s}$$
Any sensor report exhibiting $|dx/dt| > 25.0\,^\circ\text{C/s}$ is definitively an electrical transient, wire chafing, or ADC glitch.

#### 2.2 Transducer Persistence / Sticking
Analog transducers subjected to continuous engine combustion vibration exhibit high-frequency micro-jitter ($\sigma > 0.05$). A sensor reading that remains identical down to float precision for $N_{\text{persist}} \ge 30$ continuous samples is flagged as `SENSOR_FROZEN`.

#### 2.3 Sensor Range Bounds
- CHT: $[-20\,^\circ\text{C}, 260\,^\circ\text{C}]$
- EGT: $[50\,^\circ\text{C}, 950\,^\circ\text{C}]$
- Oil Pressure: $[0.2\,\text{bar}, 8.0\,\text{bar}]$
- Fuel Flow: $[0.0\,\text{L/h}, 60.0\,\text{L/h}]$

---

### 3. Arbitration Logic & Classifier Output

The supervised disambiguation model evaluates the 175-feature vector in `data/model_ready/sensor_disambiguation/`:
- **Accuracy Target:** $> 95\%$ balanced accuracy separating true plant failures from sensor errors.
- **POH Guidance:**
  - `SENSOR_FAULT`: Advises operator to disregard reading, rely on redundant channel, and log avionics maintenance post-flight.
  - `PHYSICAL_PLANT_FAULT`: Triggers active engine health degradation and contingency checklists.
