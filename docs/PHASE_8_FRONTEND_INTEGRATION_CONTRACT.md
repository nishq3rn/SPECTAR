# PROJECT SPECTAR — SPEC-DOC-116
## Frontend Integration Contract and Telemetry Stream Data Bindings
**Document ID:** SPEC-DOC-116  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Frontend Interface Contract & Data Binding Specification  
**Author:** Frontend Systems Engineer & Digital Twin Architect

---

### 1. Executive Summary

Project SPECTAR features a real-time engineering monitoring interface. To guarantee frontend stability, prevent runtime exceptions, and preserve existing contract test suites (`node frontend/tests/test_frontend_contracts.mjs`), `SPEC-DOC-116` specifies the frontend data binding contracts for Phase 8 telemetry updates.

Existing frontend contract schemas remain 100% compliant and unaffected. Telemetry and digital-twin data bindings are additive extensions designed to populate gauges, charts, and status indicators seamlessly.

---

### 2. Frontend Component Data Mappings

The frontend UI binds to the following telemetry schemas:

#### 2.1 Engine Gauges & Primary Displays
- **Crankshaft Speed Gauge:** Bound to `state_vector.engine_speed_rpm` (Display range: 0 – 3500 RPM, redline at 3880 RPM).
- **Manifold Air Pressure (MAP):** Bound to `state_vector.manifold_pressure_bar` (Display range: 0.0 – 2.5 bar).
- **Fuel Flow Indicator:** Bound to `state_vector.fuel_flow_lph` (Display range: 0 – 50 L/h).
- **Exhaust Gas Temperature (EGT):** Bound to `state_vector.exhaust_gas_temperature_c` (Display range: 0 – 950 °C).

#### 2.2 Thermal & Fluid Monitoring Cards
- **Cylinder Head Temp (CHT):** Bound to `state_vector.cylinder_head_temperature_c` (Warning threshold: 240 °C).
- **Coolant Temperature:** Bound to `state_vector.coolant_temperature_c` (Warning threshold: 103 °C).
- **Oil Sump Temperature:** Bound to `state_vector.oil_temperature_c` (Warning threshold: 135 °C).
- **Oil Delivery Pressure:** Bound to `state_vector.oil_pressure_bar` (Nominal: 2.5 – 6.5 bar; Low Warning: < 2.0 bar).

#### 2.3 Health Index & Diagnostic Advisory Banner
- **Composite Health Score:** Bound to `health_index` (Floating point 0.0 – 100.0, rendered as circular progress bar with green/amber/red color stops).
- **State Version & Timestamp:** Bound to `state_version` and `timestamp` (UTC string formatted).
- **Diagnostic Advisory Text:** Bound to `diagnostic_advisory` (Displays physical discrepancy notes or AI anomaly tags).

---

### 3. Source Mode Indication Pill

To guarantee operational awareness, the UI header displays an immutable **Source Mode Pill**:
- **Recorded Replay:** Displayed as `RECORDED [dataset_name] (1.0x)` (Amber background).
- **Physics Simulation:** Displayed as `SIMULATED [scenario_name]` (Cyan background).
- **Live Telemetry Stream:** Displayed as `LIVE STREAM (Unverified Hardware)` (Red outline pill).

This ensures operators are never in doubt about whether live or synthetic data is powering the digital-twin model.
