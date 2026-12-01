# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 4 Deliverable 6: Fault Injection Architecture & Degradation Progression Mechanics
**Document ID:** `SPEC-DOC-047`  
**Classification:** Proprietary / Predictive Maintenance & Reliability Engineering  
**Reference Engine:** Austro Engine AE330 (E4P-C)  
**Status:** Approved / Model Implemented

---

### 1. Architectural Philosophy: Physical vs Sensor Fault Isolation

A core engineering principle of Project SPECTAR is the absolute architectural separation between **Physical Engine Faults** (actual thermodynamic, mechanical, or fluid degradation of the engine plant) and **Sensor Measurement Faults** (instrumentation, transducer, or signal corruption errors).

```mermaid
flowchart TD
    subgraph EnginePlant ["Physical Engine Plant (Internal Ground Truth)"]
        PhysicsState["Thermodynamic & Mechanical Equations<br/>(P_brake, T_cht, T_cool, P_oil, MAF, EGT)"]
    end

    subgraph PhysFaultEngine ["Physical Fault Injection Engine"]
        PhysFaults["- Injector Coking (Nozzle Area Drop)<br/>- Cylinder Misfire (Combustion Loss)<br/>- Radiator Fouling (Airflow Resistance)<br/>- Coolant Leak (Capacitance Drop)<br/>- Oil Relief Valve Failure (Pressure Loss)<br/>- Intake Filter Restriction (Boost Choke)"]
    end

    subgraph SensorModel ["Transducer Observation Model"]
        Transducer["Sensor Specs (Noise sigma, ADC Quantization)"]
    end

    subgraph SensorFaultEngine ["Sensor Fault Injection Engine"]
        SensFaults["- Sensor Calibration Bias (+Delta)<br/>- Thermocouple Drift (Rate * dt)<br/>- Signal Dropout (NaN)<br/>- Elevated Electrical Noise"]
    end

    PhysFaults -->|Alters Thermodynamics| PhysicsState
    PhysicsState -->|True States `<col>_gt`| Transducer
    Transducer -->|Nominal Observed `<col>`| SensFaults
    SensFaults -->|Corrupted Channel `<col>`| TelemetryOutput["Reported Sensor Telemetry"]
```

#### 1.1 Why This Separation is Mandatory
- **Anti-Confounding:** A clogged radiator causes physical coolant temperature to rise, which in turn heats the oil and affects lubricant viscosity. In contrast, a drifted coolant temperature sensor reports an elevated value while the engine metal and oil remain at nominal temperatures.
- **Root Cause Isolation:** Machine learning diagnostic algorithms must distinguish between genuine engine distress (requiring mission abort or emergency descent) and instrumentation failure (permitting continued safe flight under backup avionics).
- **Benchmark Ground Truth:** By storing both ground truth physical parameters (`<col>_gt`) and measured channels (`<col>`), SPECTAR provides unambiguous supervision targets for model training and residual generation.

---

### 2. Time-Varying Fault Progression Profiles

The fault engine (`digital_twin/simulation/fault_models.py`) supports three parameterized temporal progression profiles:

```mermaid
xychart-beta
    title "Fault Progression Severity Over Time"
    x-axis ["0s (Pre-Onset)", "Onset", "Mid-Ramp", "Full Severity", "Post-Onset"]
    y-axis "Severity (0.0 to 1.0)" 0.0 --> 1.0
    line [0.0, 0.0, 0.5, 1.0, 1.0]
```

#### 2.1 Profile Types
1. **`STEP` (Sudden Abrupt Failure):**
   $$s(t) = \begin{cases} 0.0 & \text{for } t < t_{\text{onset}} \\ S_{\text{target}} & \text{for } t \ge t_{\text{onset}} \end{cases}$$
   *Aerospace analogue:* Relief valve spring snap, sudden debris impact, broken electrical lead.

2. **`LINEAR_RAMP` (Gradual Incipient Degradation):**
   $$s(t) = \begin{cases} 0.0 & \text{for } t < t_{\text{onset}} \\ S_{\text{target}} \cdot \min\left( 1.0, \frac{t - t_{\text{onset}}}{\tau_{\text{ramp}}} \right) & \text{for } t \ge t_{\text{onset}} \end{cases}$$
   *Aerospace analogue:* Fuel injector nozzle coking, radiator insect fouling, air filter dust loading.

3. **`INTERMITTENT` (Cyclic Fault Activation):**
   $$s(t) = \begin{cases} 0.0 & \text{for } t < t_{\text{onset}} \\ S_{\text{target}} & \text{if } (t - t_{\text{onset}}) \bmod T_{\text{cycle}} < T_{\text{on}} \\ 0.0 & \text{otherwise} \end{cases}$$
   *Aerospace analogue:* Intermittent wiring harness loose connection, sticking valve guide.

---

### 3. Detailed Physical Fault Mechanics & Governing Equations

#### 3.1 Fuel Injector Nozzle Coking (`INJECTOR_COKING`)
Carbon deposition inside the micro-orifices of the common-rail piezoelectric injector reduces the effective flow area $A_{\text{eff}}$, decreasing delivered fuel volume per stroke:
$$u_{f,i}(t) = u_{f,\text{nominal}} \cdot \left[ 1.0 - 0.40 \cdot s_i(t) \right]$$
*Physical Consequence:*
- The affected cylinder produces lower indicated torque $T_{\text{ind},i}$.
- Cylinder exhaust gas temperature $T_{\text{egt},i}$ drops due to reduced thermal energy release.
- Torque balance variance across cylinders increases, generating detectable rotational vibration flutter at engine firing frequency.

#### 3.2 Cylinder Combustion Misfire (`CYLINDER_MISFIRE`)
Simulates ignition failure, valve seal blowby, or total injector blockage:
$$\eta_{\text{comb},i}(t) = 1.0 - 0.95 \cdot s_i(t)$$
*Physical Consequence:*
- Indicated torque of the affected cylinder collapses towards zero ($T_{\text{ind},i} \to 0$).
- Individual cylinder EGT plummets from $\approx 650\,^\circ\text{C}$ down towards charge air temperature ($\approx 150\,^\circ\text{C}$) as unburned intake air is pumped into the exhaust runner.
- Remaining three cylinders must deliver higher individual torque under governor demand, causing their EGTs and CHTs to rise slightly.
- Massive 0.5-order crankshaft vibration is induced.

#### 3.3 Radiator Heat Exchanger Fouling (`RADIATOR_FOULING`)
Simulates dust, insect debris, or mud accumulation on the aircraft belly radiator core:
$$\epsilon_{\text{rad}}(t) = \epsilon_{\text{rad,clean}} \cdot \left[ 1.0 - 0.65 \cdot s(t) \right]$$
*Physical Consequence:*
- Radiator heat rejection capability drops by up to $65\%$.
- Engine coolant temperature $T_{\text{cool}}$ increases steadily from nominal $80\,^\circ\text{C}$ towards the certified $100\,^\circ\text{C}$ redline.
- Cylinder head temperature $T_{\text{cht}}$ rises due to reduced temperature gradient to the coolant jacket.
- Lubrication oil temperature $T_{\text{oil}}$ rises due to diminished heat transfer in the oil-water heat exchanger.

#### 3.4 Lubrication System Oil Pressure Collapse (`OIL_PRESSURE_LOSS`)
Simulates a stuck-open pressure relief valve or oil pump internal seal bypass:
$$P_{\text{relief,stuck}} = \text{True}$$
$$P_{\text{gallery}}(t) = \text{clip}\left( P_{\text{unreg}} \cdot 0.25 \cdot (1 - 0.70 \cdot s(t)), 0.8\,\text{bar}, 1.5\,\text{bar} \right)$$
*Physical Consequence:*
- Gallery gauge pressure instantly collapses from nominal $4.5-6.5\,\text{bar}$ down to $\le 1.5\,\text{bar}$, breaching the EASA minimum continuous limit ($2.5\,\text{bar}$).
- Oil viscosity and oil temperature initially remain nominal, providing a signature distinguishing mechanical pump/valve failure from thermal breakdown.

#### 3.5 Induction Air Filter Restriction (`INTAKE_RESTRICTION`)
Simulates air filter ingestion of particulate matter, snow, or intake duct icing:
$$\Delta P_{\text{filter}}(t) = \Delta P_{\text{clean}} + \left[ 0.20\,\text{bar} \cdot s(t) \right]$$
*Physical Consequence:*
- Compressor inlet pressure $P_{\text{comp,in}}$ drops by up to $20.0\,\text{kPa}$.
- Compressor pressure ratio $\pi_c$ reaches its aerodynamic limit ($\pi_{c,\max} = 3.25$), causing delivered boost pressure (MAP) to drop.
- Mass air flow (MAF) decreases, reducing available power at high altitudes.
- Compressor discharge temperature rises due to higher compression work, increasing thermal stress on the CAC.

---

### 4. Detailed Sensor Fault Mechanics & Formulation

Sensor faults modify the reported telemetry values output by transducers without altering the physical equations of the engine plant.

| Fault ID | Target Channel | Progression Type | Parameters | Physical Reality vs Sensor Report |
| :--- | :--- | :--- | :--- | :--- |
| **`EGT_3_DRIFT`** | `egt_3_c` | `LINEAR_RAMP` | Rate $= +0.20\,^\circ\text{C/s}$, $\tau_{\text{ramp}} = 600\,\text{s}$ | Actual cylinder combustion is healthy; measured EGT reads falsely elevated ($+120\,^\circ\text{C}$). |
| **`CHT_BIAS`** | `cht_avg_c` | `STEP` | Bias $= +25.0\,^\circ\text{C}$ | Cylinder metal is cool; sensor shows instant step upward. |
| **`MAP_DROPOUT`** | `manifold_pressure_bar`| `INTERMITTENT` | $T_{\text{cycle}} = 45\,\text{s}$, $T_{\text{on}} = 30\,\text{s}$ | Turbo boost is stable; signal periodically drops to `NaN`. |
| **`RPM_NOISE`** | `engine_rpm` | `STEP` | Noise sigma $= 25.0\,\text{RPM}$ | Crank rotation is smooth; tachometer displays elevated flutter. |

---

### 5. Official Phase 4 Fault Scenario Matrix

The table below catalogs the fault configurations embedded in the official benchmark synthetic dataset (`data/manifests/fault_scenario_registry.csv`):

| Scenario ID | Primary Fault Injected | Fault Category | Onset ($t_{\text{onset}}$) | Ramp Duration | Target Severity |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`SCENARIO_01_NOMINAL_FLIGHT`** | None (Nominal) | N/A | N/A | N/A | 0.0 |
| **`SCENARIO_02_HIGH_ALTITUDE_LOITER`**| None (Nominal High Alt) | N/A | N/A | N/A | 0.0 |
| **`SCENARIO_03_HOT_DAY_ISA30_CLIMB`** | Atmospheric Stress ($\Delta T_{\text{ISA}}=+30\,\text{K}$) | Environment | 0 s | Step | 1.0 |
| **`SCENARIO_04_INJECTOR_COKING`** | Cylinder 1 Injector Coking | Physical Plant | 300 s | 300 s | 1.0 (40% flow drop) |
| **`SCENARIO_05_CYLINDER_MISFIRE`** | Cylinder 1 Combustion Misfire | Physical Plant | 250 s | 30 s | 1.0 (95% power loss) |
| **`SCENARIO_06_RADIATOR_FOULING`** | Radiator Core Blockage | Physical Plant | 200 s | 400 s | 1.0 (65% heat drop) |
| **`SCENARIO_07_OIL_PRESSURE_LOSS`** | Pressure Relief Valve Stuck | Physical Plant | 150 s | 10 s | 1.0 (Collapse to 1.2 bar)|
| **`SCENARIO_08_INTAKE_RESTRICTION`** | Air Filter Clogging | Physical Plant | 250 s | 350 s | 1.0 (0.20 bar drop) |
| **`SCENARIO_09_EGT_SENSOR_DRIFT`** | Cylinder 3 Thermocouple Drift | Sensor Error | 200 s | 600 s | Drift $+0.20\,^\circ\text{C/s}$ |
