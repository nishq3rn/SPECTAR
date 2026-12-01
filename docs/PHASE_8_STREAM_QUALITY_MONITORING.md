# PROJECT SPECTAR — SPEC-DOC-107
## Real-Time Stream Quality Monitoring and Sensor Health Auditing
**Document ID:** SPEC-DOC-107  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Sensor Quality Assurance & Anomaly Screening Specification  
**Author:** Data-Quality Specialist & Aerospace Instrumentation Engineer

---

### 1. Executive Summary

Sensor failures on MALE UAVs can introduce misleading deviations that mimic severe internal engine faults. Feeding corrupt sensor measurements into a digital twin can cause false alarms or erroneous health index degradation.

`SPEC-DOC-107` establishes the real-time sensor quality monitoring system implemented in [telemetry/quality/stream_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/quality/stream_validator.py) and [telemetry/quality/sensor_quality.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/quality/sensor_quality.py).

Every streaming channel is assessed continuously against three rigorous quality tests:
1. **Range Bounds (Physical Plausibility):** Detection of electrical open/short circuit extremes.
2. **Rate-of-Change (Spike Detection):** Detection of physically impossible signal discontinuities.
3. **Sensor Freeze (Stuck Value Detection):** Detection of ADC lockup or frozen transducer logic.

---

### 2. Quality Classification Taxonomy

Every audited sensor observation is classified into one of the following states (`QualityStatus`):

| Quality Status | Description | Action Taken | Confidence Score |
| :--- | :--- | :--- | :---: |
| **`HEALTHY`** | Measurement is within range, continuous, and dynamic. | Propagated to Digital Twin Core. | $1.0$ |
| **`DEGRADED`** | Minor noise or near-threshold drift observed. | Passed to twin with elevated uncertainty. | $0.60 – 0.80$ |
| **`OUT_OF_BOUNDS`** | Value exceeds certified physical or transducer limits. | **Masked from twin.** Emits warning event. | $0.0$ |
| **`SUSPECT_SPIKE`** | Rate of change exceeds mechanical/thermal capability. | **Masked from twin.** Held at prior value. | $0.30$ |
| **`STUCK_VALUE`** | Zero variance observed over $N \ge 25$ active frames. | **Flagged as frozen.** Emits diagnostic advisory. | $0.20$ |
| **`DROPOUT`** | Expected sample omitted or corrupted in transit. | Forward-filled within hold horizon. | $0.50$ |

---

### 3. Detection Algorithms and Mathematical Formulations

#### 3.1 Range Bounds Check
Given channel limits $[y_{\min}, y_{\max}]$ from the sensor registry:
$$\text{Status} = \begin{cases} \text{OUT\_OF\_BOUNDS}, & \text{if } y_k < y_{\min} \text{ or } y_k > y_{\max} \\ \text{HEALTHY}, & \text{otherwise} \end{cases}$$

#### 3.2 Rate-of-Change (Spike) Check
For consecutive samples separated by $\Delta t \in [0.001, 1.0]\,\text{s}$:
$$\dot{y}_k = \frac{|y_k - y_{k-1}|}{\Delta t}$$
If $\dot{y}_k > \dot{y}_{\max}$, the sample is tagged `SUSPECT_SPIKE`. For example, engine speed cannot accelerate faster than $\dot{\omega}_{\max} = 2500\,\text{RPM/s}$ due to rotational inertia ($J_{\text{eff}} = 0.28\,\text{kg}\cdot\text{m}^2$). Any step jump $> 1500\,\text{RPM}$ in $50\,\text{ms}$ is an electrical transducer artifact.

#### 3.3 Stuck Sensor (Freeze) Check
For dynamic channels (`engine_speed_rpm`, `manifold_pressure_bar`) operating above ground idle ($y_k > 500\,\text{RPM}$), variance over a rolling window $W = 25$ frames is computed:
$$\Delta y_{\text{window}} = \max_{j \in W}(y_j) - \min_{j \in W}(y_j)$$
If $\Delta y_{\text{window}} < 10^{-4}$, the channel is tagged `STUCK_VALUE`. Real combustion engines always produce measurable cyclic crankshaft acceleration variations; perfectly flat readings indicate bus lockup.

---

### 4. Quality Event Dispatching

Quality failures automatically dispatch events via [telemetry/quality/quality_events.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/quality/quality_events.py). Events are logged to SQLite and surfaced through `/api/v1/telemetry/events`.
