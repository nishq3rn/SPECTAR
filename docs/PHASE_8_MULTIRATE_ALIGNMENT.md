# PROJECT SPECTAR — SPEC-DOC-106
## Multi-Rate Sensor Channel Alignment and Zero-Order Hold Specification
**Document ID:** SPEC-DOC-106  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Signal Processing & Temporal Synchronization Architecture  
**Author:** Signal-Processing Specialist & Propulsion Data Engineer

---

### 1. Executive Summary

Aero-piston engine sensors sample at fundamentally different physical bandwidths:
- **Fast Dynamic Channels (10–20 Hz):** Crankshaft speed (`engine_speed_rpm`), manifold air pressure (`manifold_pressure_bar`), and throttle lever position (`throttle_pct`).
- **Intermediate Flow Channels (5–10 Hz):** Fuel volumetric flow (`fuel_flow_lph`) and oil delivery pressure (`oil_pressure_bar`).
- **Slow Thermal Channels (0.5–2 Hz):** Cylinder head temperature (`cylinder_head_temperature_c`), coolant temperature (`coolant_temperature_c`), and oil sump temperature (`oil_temperature_c`).
- **Low-Rate Atmospheric Channels (0.2–1 Hz):** Outside air temperature (`ambient_temperature_c`) and static barometric pressure (`ambient_pressure_bar`).

The digital twin requires a complete, synchronized state vector at every observer evaluation tick. `SPEC-DOC-106` specifies the Multi-Rate Sensor Alignment Engine implemented in [telemetry/synchronisation/multirate_aligner.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/synchronisation/multirate_aligner.py).

---

### 2. Zero-Order Hold (ZOH) with Physical Expiration Horizons

Project SPECTAR employs a causal Zero-Order Hold (ZOH) forward-fill mechanism bounded by channel-specific physical hold limits:
$$\hat{y}_i(t) = y_i(t_{\text{last}, i}) \quad \text{for } t - t_{\text{last}, i} \le \tau_{\text{hold}, i}$$

If the elapsed time exceeds the certified hold horizon ($\Delta t > \tau_{\text{hold}, i}$), forward-fill is terminated. The channel is marked as **missing**, and a sensor dropout alert is emitted.

#### Certified Hold Horizons

| Channel Group | Sensor Channels | Nominal Rate | Maximum Hold Horizon ($\tau_{\text{hold}}$) | Rationale |
| :--- | :--- | :---: | :---: | :--- |
| **Mechanical Dynamics** | `engine_speed_rpm`, `manifold_pressure_bar` | 10–20 Hz | **0.20 s** | Rotational inertia responds within 150–200 ms during throttle transients. |
| **Fluid & Pressure** | `oil_pressure_bar`, `fuel_flow_lph` | 5–10 Hz | **0.50 s** | Hydraulic and common-rail pump dynamics settle within 500 ms. |
| **Exhaust Gas** | `exhaust_gas_temperature_c` | 5 Hz | **1.0 s** | Fast thermocouple time constants ($\tau \approx 0.8\,\text{s}$). |
| **Thermal Masses** | `cylinder_head_temperature_c` | 1 Hz | **2.5 s** | High metal thermal capacitance; state changes slowly. |
| **Liquid Coolant/Oil**| `coolant_temperature_c`, `oil_temperature_c` | 1 Hz | **3.0 s** | Large fluid volume; thermal time constant $> 15\,\text{s}$. |
| **Atmospheric State** | `ambient_pressure_bar`, `ambient_temperature_c` | 0.5–1 Hz | **5.0 s** | Environmental flight levels change gradually. |

---

### 3. Aligned Frame Structure

The aligner produces an `AlignedFrame` dataclass:
- `timestamp`: Unified master alignment timestamp.
- `channels`: Dictionary of current and held physical measurement values.
- `derived_channels`: Set of channel names forward-filled from earlier timestamps.
- `missing_channels`: Set of required channels that have exceeded their hold limits.
- `is_complete`: Boolean flag set to `True` only when all required channels are present or validly held.

---

### 4. Integrity Protection

Forward-filled channels are strictly tagged in the telemetry provenance record. The Digital Twin Observer uses this tagging to appropriately scale observation noise matrices ($R_k$) in Kalman/Luenberger state updates: forward-filled values receive higher observation uncertainty to avoid over-weighting aged measurements.
