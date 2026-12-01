# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Mission Profile Representation and Validation Model
**Document ID:** `SPEC-DOC-144`  
**Classification:** Mission Systems Engineering  
**Subsystem:** Mission Reliability (`mission_reliability/profiles/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Purpose and Scope

This specification defines the formal data schema, flight segment representations, and validation mechanics for flight mission profiles in Project SPECTAR. A mission profile decomposes an operational UAV sortie into discrete flight phases with defined power requirements, altitudes, thermal envelopes, durations, and criticality constraints.

### 2. Segment Taxonomy and Hierarchy

A mission profile consists of sequential, non-overlapping flight segments:
1. `STARTUP_TAXI`: Ground operations, low power (< 30 kW), warming up oil and coolant to operational thresholds.
2. `TAKEOFF`: Maximum Takeoff Power (132 kW, 3880 RPM), time-limited to 5 minutes per EASA TCDS E.200. Maximum thermal and mechanical stress.
3. `CLIMB`: High continuous power (100–126 kW), high pitch angle, decreasing ambient density and cooling airflow.
4. `INGRESS_CRUISE`: High-speed or economical transit cruise (70–95 kW), stable operating temperatures.
5. `LOITER_OBSERVATION`: Long-endurance on-station patrol (50–75 kW), maximum fuel economy regime, minimum specific fuel consumption.
6. `EGRESS_CRUISE`: Return transit (70–95 kW), critical reserve management.
7. `DESCENT`: Low power (20–40 kW), low thermal generation, risk of engine overcooling in rapid descent.
8. `APPROACH_LANDING`: Moderate power (40–60 kW), high go-around readiness, high consequence of uncommanded power loss.
9. `POST_FLIGHT_COOLDOWN`: Ground idle, turbocharger cooldown, post-mission system checks.

### 3. Data Schema & Requirements Representation

Each segment is modeled by `SegmentRequirements` containing:
- `required_power_kw`: Minimum mechanical power required for steady flight in that segment.
- `maximum_duration_s`: Planned duration of the segment in seconds.
- `altitude_m`: Nominal operating altitude (MSL).
- `airspeed_kmh`: Expected indicated/true airspeed (or `None` if airframe spec unavailable).
- `criticality`: Segment failure criticality (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
- `allowable_power_derate`: Maximum tolerable power reduction before segment objectives fail.
- `max_coolant_temp_c` / `min_oil_press_bar`: Subsystem operating constraint envelopes.

### 4. Profile Validation Rules

The `ProfileValidator` enforces rigorous aerospace integrity checks:
1. **Takeoff Power Limit:** Takeoff power cannot exceed 132 kW (Austro AE330 certified limit).
2. **Takeoff Time Limit:** Duration of takeoff segment cannot exceed 300 seconds (5 minutes).
3. **Continuous Power Limit:** Continuous cruise/climb segments cannot exceed 126 kW.
4. **Sequence Sanity:** Profile must contain at least one propulsion segment; takeoff must precede descent; startup must precede takeoff.
5. **Duration Consistency:** Cumulative segment durations must match total planned mission duration.
6. **Airframe Independence:** If aircraft fuel capacity or cruise speed are missing, validation issues a warning rather than failing, allowing the engine-health twin to operate with conservative segment estimates.

### 5. Architectural References
- Implementation: [mission_profile.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/profiles/mission_profile.py)
- Validator: [profile_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/mission_reliability/profiles/profile_validator.py)
- Standard Configurations: [male_uav_standard_patrol.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/mission_profiles/male_uav_standard_patrol.yaml), [da42_reconnaissance_profile.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/mission_profiles/da42_reconnaissance_profile.yaml)
