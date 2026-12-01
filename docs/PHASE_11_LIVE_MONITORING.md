# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Live Telemetry Monitoring & Replay Interface
**Document ID:** `SPEC-DOC-164`  
**Classification:** Real-Time Telemetry & Systems Interface  
**Subsystem:** Telemetry Module (`frontend/src/pages/LiveMonitoringPage.tsx`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 18, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Architectural Scope

The **Live Monitoring Page** connects directly to the Phase 8 telemetry pipeline (`telemetry/`) and Phase 8 replay engine (`backend/app/api/v1/replay.py`).

It supports:
- Dynamic rendering of all sensor channels declared in `configs/sensor_registry.yaml`.
- Real-time time-series plots with sliding historical window (default 60–300 seconds).
- Integrated flight replay controls with scrubbing and variable playback speed.
- Channel quality status indicators (Stuck, Noise, Spike, Valid).

### 2. Supported Sensor Channels

Telemetry channels dynamically rendered from the registry:
1. `engine_speed_rpm`: Engine crankshaft rotational speed [RPM].
2. `manifold_pressure_bar`: Turbocharger boost / manifold absolute pressure [bar].
3. `coolant_temperature_c`: Cylinder water jacket liquid coolant temperature [°C].
4. `oil_temperature_c`: Engine sump lubricating oil temperature [°C].
5. `oil_pressure_bar`: Main gallery oil delivery pressure [bar].
6. `fuel_flow_lph`: Instantaneous volumetric fuel consumption [L/h].
7. `exhaust_gas_temperature_c`: Post-turbine exhaust gas temperature [°C].
8. `cylinder_head_temperature_c`: Cylinder head metal temperature [°C].

### 3. Replay Control Console

The page provides dedicated aerospace replay playback controls:
- **Play / Pause / Resume:** Invokes `POST /api/v1/replay/start`, `/pause`, `/resume`.
- **Step Forward:** Advances exactly 1 packet (`POST /api/v1/replay/step`), updating digital twin state synchronously.
- **Stop / Reset:** Resets replay pointer to beginning (`POST /api/v1/replay/stop`).
- **Speed Multiplier:** Selectable 0.5x, 1x, 2x, 5x, 10x (`POST /api/v1/replay/speed`).
- **Progress Scrub Bar:** Displays current row index vs total rows in active dataset.

### 4. Quality & Fault Annotation
Each sensor channel card displays its real-time quality status:
- `HEALTHY`: Nominal valid signal.
- `SUSPECT_SPIKE`: Single-frame unphysical derivative breach.
- `STUCK_VALUE`: Unvarying signal over 10+ consecutive frames while engine is running.
- `OUT_OF_BOUNDS`: Exceeding certified physical sensor range.
- `EXCESSIVE_NOISE`: High-frequency variance exceeding calibrated sigma band.
