# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Frontend UI Integration & Visualization Architecture
**Document ID:** `SPEC-DOC-157`  
**Classification:** Frontend Systems Engineering  
**Subsystem:** Frontend UI (`frontend/src/`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Scope & Guidelines

In strict accordance with Project SPECTAR guidelines:
- **No UI Overhauls / Disruptions:** Existing frontend panels and node contract tests must remain 100% compliant and functioning.
- **Contract Compatibility:** The mission reliability API responses conform to established backend JSON formatting patterns.

### 2. Frontend Interface Integration Points

The mission assessment outputs map directly to user interface components:
1. **Mission Feasibility & Status Banner:**
   - Consumes `GET /api/v1/mission/latest`.
   - Displays current assessment state (`ASSESSMENT_AVAILABLE`, `ELEVATED_CONCERN`, `INDETERMINATE`).
   - Renders operational status pill (Green: NOMINAL, Yellow: ELEVATED, Orange: HIGH, Red: CRITICAL).
2. **Segment Power Margin Chart:**
   - Visualizes segment-by-segment bar chart showing rated, available, and required power.
   - Highlights negative power margins in amber/red.
3. **Fuel Endurance & Range Gauge:**
   - Shows remaining usable fuel, instantaneous burn rate, and calculated endurance margin against remaining mission duration.
   - If airframe fuel spec is missing, displays "Spec Not Configured" indicator instead of fabricated values.
4. **Active Risk Contributors Table:**
   - Tabular view of active contributors with subsystem tags, severity badges, and recommended operator actions.
5. **Scenario Comparison Panel:**
   - Allows operators to toggle between `BASELINE_HEALTHY`, `MODERATE_THERMAL_DEGRADATION`, `OIL_PRESSURE_EMERGENCY`, and `SENSOR_STARVATION` to preview impact on power margins.

### 3. Verification & Compliance
- The frontend contracts are verified by `frontend/tests/test_frontend_contracts.mjs`.
