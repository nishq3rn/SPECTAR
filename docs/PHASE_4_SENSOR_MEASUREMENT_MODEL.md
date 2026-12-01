# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 4 Deliverable 7: Sensor Measurement & Transducer Observation Model
**Document ID:** `SPEC-DOC-048`  
**Classification:** Proprietary / Instrumentation & Avionics Signal Processing  
**Reference Engine:** Austro Engine AE330 (E4P-C)  
**Status:** Approved / Model Implemented

---

### 1. Transducer Modeling Objectives & Dual-Representation Framework

In real-world flight operations, onboard avionics never observe the exact mathematical state of an aero-piston engine. Measurements gathered by sensors are subject to:
1. Continuous analog electronic and electromagnetic noise.
2. Digital discretization via Analog-to-Digital Converter (ADC) quantization step sizes.
3. Transducer thermal inertia and response lags.
4. Calibration offsets and sensor drift over time.
5. Signal intermittency and transmission packet drops.

Project SPECTAR implements a **Dual-Representation Telemetry Schema**:
- Every primary physical channel exists as both an uncorrupted physical ground-truth channel (`<channel>_gt`) and an observed measurement channel (`<channel>`).
- For example: `engine_rpm_gt` represents the exact instantaneous mathematical angular velocity, while `engine_rpm` represents the noisy, digitized value recorded by the Engine Indicating and Crew Alerting System (EICAS).

```mermaid
flowchart LR
    InternalPhysics["Internal Physics Simulation<br/>(Continuous True State)"] --> GroundTruth["Ground Truth Channel<br/>`x_gt = True State`"]
    InternalPhysics --> AnalogNoise["Gaussian Noise Generator<br/>w ~ N(0, sigma^2)"]
    AnalogNoise --> Quantizer["ADC Quantization<br/>round(val / Delta) * Delta"]
    Quantizer --> SensorFaults["Sensor Fault Stage<br/>(Bias, Drift, Dropout)"]
    SensorFaults --> Measured["Reported Telemetry Channel<br/>`x = Measured Value`"]
```

---

### 2. Transducer Noise & Quantization Specifications

The table below catalogs the specific transducer noise standard deviations ($\sigma$) and quantization step sizes ($\Delta_{\text{quant}}$) modeled in `digital_twin/simulation/sensor_models.py`, based on certified aerospace sensor specifications:

| Telemetry Channel | Sensor Technology | Measurement Unit | Gaussian Noise ($\sigma$) | ADC Quantization ($\Delta$) | Calibration Tolerance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`engine_rpm`** | Reluctance Magnetic Pickup | RPM | $2.5\,\text{RPM}$ | $1.0\,\text{RPM}$ | $\pm 5.0\,\text{RPM}$ |
| **`propeller_rpm`** | Gearbox Hall Effect Sensor | RPM | $1.8\,\text{RPM}$ | $1.0\,\text{RPM}$ | $\pm 3.0\,\text{RPM}$ |
| **`manifold_pressure_bar`**| Piezoresistive Silicon Sensor | bar | $0.008\,\text{bar}$ | $0.005\,\text{bar}$ | $\pm 0.02\,\text{bar}$ |
| **`manifold_temp_c`** | RTD Platinum PT1000 | $^\circ\text{C}$ | $0.40\,^\circ\text{C}$ | $0.10\,^\circ\text{C}$ | $\pm 0.8\,^\circ\text{C}$ |
| **`mass_air_flow_kg_s`** | Hot-Film Anemometer | kg/s | $0.0010\,\text{kg/s}$ | $0.0005\,\text{kg/s}$ | $\pm 0.003\,\text{kg/s}$ |
| **`cht_1_c` … `cht_4_c`** | Type K Thermocouple | $^\circ\text{C}$ | $0.50\,^\circ\text{C}$ | $0.10\,^\circ\text{C}$ | $\pm 1.5\,^\circ\text{C}$ |
| **`egt_1_c` … `egt_4_c`** | Inconel-Sheathed Type K | $^\circ\text{C}$ | $1.80\,^\circ\text{C}$ | $0.50\,^\circ\text{C}$ | $\pm 3.0\,^\circ\text{C}$ |
| **`coolant_temp_c`** | NTC Thermistor | $^\circ\text{C}$ | $0.40\,^\circ\text{C}$ | $0.10\,^\circ\text{C}$ | $\pm 0.5\,^\circ\text{C}$ |
| **`oil_temperature_c`** | NTC Thermistor | $^\circ\text{C}$ | $0.40\,^\circ\text{C}$ | $0.10\,^\circ\text{C}$ | $\pm 0.5\,^\circ\text{C}$ |
| **`oil_pressure_bar`** | Ceramic Capacitive Transducer| bar | $0.025\,\text{bar}$ | $0.010\,\text{bar}$ | $\pm 0.05\,\text{bar}$ |
| **`fuel_flow_lph`** | Positive Displacement Flowmeter| L/h | $0.20\,\text{L/h}$ | $0.10\,\text{L/h}$ | $\pm 0.50\,\text{L/h}$ |
| **`brake_power_kw`** | FADEC Computed Channel | kW | $0.80\,\text{kW}$ | $0.10\,\text{kW}$ | $\pm 2.0\,\text{kW}$ |
| **`vibration_g`** | Piezoelectric Accelerometer | g | $0.05\,\text{g}$ | $0.01\,\text{g}$ | $\pm 0.10\,\text{g}$ |

---

### 3. Mathematical Observation Formulation

For any ground truth physical state $x_{\text{gt}}(t)$, the reported measurement $x_{\text{meas}}(t)$ is synthesized in three stages:

#### 3.1 Stage 1: Additive Transducer Noise
$$x_{\text{noisy}}(t) = x_{\text{gt}}(t) + w(t)$$
$$w(t) \sim \mathcal{N}\left( 0, \sigma_{\text{sensor}}^2 \right)$$
where Gaussian pseudo-random generation is keyed to a deterministic seed (`random_seed=42`) to guarantee experimental reproducibility.

#### 3.2 Stage 2: ADC Quantization Discretization
$$x_{\text{quant}}(t) = \text{round}\left( \frac{x_{\text{noisy}}(t)}{\Delta_{\text{quant}}} \right) \cdot \Delta_{\text{quant}}$$
This discretization replicates the finite-word-length digital representation of aerospace bus converters (e.g. ARINC 429 16-bit or 19-bit data words).

#### 3.3 Stage 3: Sensor Fault Injection (If Active)
If the sensor channel is designated as a fault target:
- **Additive Bias:** $x_{\text{meas}}(t) = x_{\text{quant}}(t) + \Delta_{\text{bias}} \cdot s(t)$
- **Linear Drift:** $x_{\text{meas}}(t) = x_{\text{quant}}(t) + r_{\text{drift}} \cdot (t - t_{\text{onset}}) \cdot s(t)$
- **Intermittent Dropout:** $x_{\text{meas}}(t) = \text{NaN}$ during dropout windows
- **Nominal Condition:** $x_{\text{meas}}(t) = x_{\text{quant}}(t)$

---

### 4. Preservation of Mathematical Ground Truth

In all synthetic datasets generated by SPECTAR, the ground truth state vector is preserved in parallel with the measured channels:
1. **Residual Computation:** A digital twin estimator can compute innovation residuals:
   $$r_x(t) = x_{\text{meas}}(t) - \hat{x}_{\text{twin}}(t)$$
   and compare directly against ground truth error:
   $$e_x(t) = x_{\text{gt}}(t) - \hat{x}_{\text{twin}}(t)$$
2. **Virtual Sensing Supervised Training:** Machine learning models trained to estimate unmeasured parameters (e.g. `volumetric_efficiency`, `bmep_bar`, `power_reserve_kw`) can use the exact `_gt` columns as regression targets during offline supervised training.
3. **Traceability:** Every simulated row maintains complete auditability between what the pilot/autopilot saw and what physically occurred in the engine core.
