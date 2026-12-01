# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Engine Health to Mission Impact Mapping Framework
**Document ID:** `SPEC-DOC-146`  
**Classification:** Systems Engineering & Fault Effects Analysis  
**Subsystem:** Mission Reliability (`mission_reliability/impact/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Architectural Philosophy

Engine health diagnostics (Phase 9) provide identified faults, component degradation levels, and residual deviations. However, an operational pilot or mission commander requires answers to operational questions:
- *Can we climb to mission altitude (18,000 ft)?*
- *Can we maintain station on target for 6 hours?*
- *Is there risk of forced landing or loss of propulsion?*

The **Health-to-Mission Impact Mapping Framework** bridges the gap between mechanical diagnostics and operational consequences.

### 2. Supported Impact Taxonomies

The `HealthImpactRegistry` maps confirmed fault classes and severity levels to five primary operational impacts:
1. `POWER_LIMITATION`: Limits maximum available engine power (derating $\delta_P \in [0.05, 0.40]$). Caused by turbocharger leakage, intercooler restriction, injector clogging, or degraded compression.
2. `FUEL_CONSUMPTION_INCREASE`: Increases specific fuel consumption (penalty $\delta_{\text{burn}} \in [5\%, 35\%]$). Caused by injector spray pattern asymmetry, EGR drift, or high rotational friction.
3. `THERMAL_ENVELOPE_RESTRICTION`: Restricts maximum continuous throttle or high ambient temperature operation. Caused by coolant leak, heat exchanger fouling, or oil cooler bypass malfunction.
4. `OIL_SYSTEM_DEGRADATION`: Reduces permissible flight duration and raises catastrophic seizure risk. Caused by low oil pressure, pump failure, or rapid oil loss.
5. `SENSOR_MEASUREMENT_UNAVAILABILITY`: Elevates epistemic uncertainty and limits automated autonomous mode confidence. Caused by stuck sensors, channel dropouts, or noisy transducers.

### 3. Quantitative Derating Mechanics

When a fault hypothesis $H_i$ is active with confidence $C_i$:
$$\delta_{\text{applied}} = \delta_{\text{base}} \times \left(0.5 + 0.5 \times C_i\right)$$
For multiple co-occurring faults, impacts are combined conservatively:
$$\delta_{\text{total}} = 1 - \prod_{j} (1 - \delta_j)$$
This prevents unbounded linear addition while ensuring compounding degradations accumulate realistically.

### 4. Implementation References
- Registry: [health_impact_registry.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/impact/health_impact_registry.py)
- Mapper: [impact_mapper.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/impact/impact_mapper.py)
- Config: [mission_impact_mapping.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/mission_impact_mapping.yaml)
