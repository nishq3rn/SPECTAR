# PROJECT SPECTAR — SPEC-DOC-110
## Telemetry to Digital-Twin Integration and Observer State Updating
**Document ID:** SPEC-DOC-110  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Digital Twin Core Systems Integration Specification  
**Author:** Aero-Piston Engine Modelling Specialist & Digital Twin Architect

---

### 1. Executive Summary

The foundational digital twin developed in Phase 7 ([physics/digital_twin/twin_core.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/physics/digital_twin/twin_core.py)) models the thermodynamics, mechanical dynamics, and heat balances of the certified Austro Engine AE330. In Phase 8, this computational twin transitions from an isolated simulation into an **active telemetry observer**.

`SPEC-DOC-110` specifies the bridge between incoming telemetry packets and the digital twin core, implemented in [telemetry/twin_integration/twin_update_service.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/twin_integration/twin_update_service.py).

---

### 2. State Observer Architecture

```mermaid
flowchart LR
    A["Validated Telemetry Packet"] --> B["MeasurementUpdater (Filter Degraded Channels)"]
    B --> C["DigitalTwinCore.update_from_telemetry()"]
    C --> D["State Transition ODE Solver (RK4)"]
    C --> E["Expected Behaviour Steady-State Maps"]
    D & E --> F["Residual Engine (Innovations: r = y_obs - y_exp)"]
    F --> G["Z-Score Normalization & Health Index (0 - 100)"]
    G --> H["StateVersionTracker (Increment Monotonic Version)"]
    H --> I["StateHistoryRepository (Commit Snapshot)"]
```

---

### 3. State Updating Sequence

1. **Stale Timestamp Check:**
   Before applying an observation, `TwinUpdateService` verifies:
   $$t_{\text{msg}} \ge \max(t_{\text{latest}}, t_{\text{twin}}) - 0.05\,\text{s}$$
   If an incoming packet carries a timestamp older than the current committed state clock, it is rejected to prevent time-reversal corruption.

2. **Quality Masking:**
   [telemetry/twin_integration/measurement_updater.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/twin_integration/measurement_updater.py) screens incoming channels against `ChannelQualityReport`. Channels flagged as `OUT_OF_BOUNDS` or `SUSPECT_SPIKE` are masked; the twin core falls back to its physics-based prediction for that step rather than ingesting corrupt measurements.

3. **Physics ODE Integration:**
   `DigitalTwinCore.update_from_telemetry()` advances the internal state vector:
   $$x_{k+1} = x_k + \int_{t_k}^{t_{k+1}} f(x(\tau), u(\tau)) \, d\tau$$
   using 4th-order Runge-Kutta numerical integration with subcycling.

4. **Innovation Residuals:**
   The residual engine evaluates discrepancies between physical observations and expected steady-state maps:
   $$r_i(t) = y_{\text{obs}, i}(t) - y_{\text{exp}, i}(t)$$
   $$z_i(t) = \frac{r_i(t)}{\sigma_i}$$

5. **State Versioning & Snapshot Commit:**
   Upon successful update, `StateVersionTracker` advances the monotonic state version ($v \leftarrow v + 1$) and commits a state snapshot to SQLite.
