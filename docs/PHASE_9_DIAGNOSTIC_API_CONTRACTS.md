# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Diagnostic REST API Contracts & Endpoint Specifications
**Document ID:** `SPEC-DOC-138`  
**Classification:** Backend REST API & Interface Control Document (ICD)  
**Subsystem:** Backend API / Diagnostics (`backend/app/api/v1/diagnostics.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Overview & Base Routing

All Phase 9 endpoints are mounted under `/api/v1/diagnostics` and conform to strict RESTful OpenAPI standards with typed Pydantic payloads.

```
Base URL: http://localhost:8000/api/v1/diagnostics
```

---

### 2. Endpoint Catalog & JSON Contracts

#### A. `GET /api/v1/diagnostics/latest`
Returns the most recent health assessment, active hypotheses, and active alerts for an engine.
- **Query Params:** `engine_id` (str, default: `"AE330_TEST_01"`)
- **Response Format:**
```json
{
  "status": "SUCCESS",
  "engine_id": "AE330_TEST_01",
  "assessment": {
    "assessment_id": "EHA_AE330_TEST_01_A1B2C3",
    "timestamp": 120.5,
    "health_index": 92.4,
    "overall_state": "NORMAL",
    "uncertainty_bounds": {
      "lower_bound": 88.2,
      "upper_bound": 96.6,
      "margin_ehi": 4.2
    },
    "subsystem_scores": {
      "LUBRICATION": {"score": 95.0, "status": "NORMAL", "degrading_factors": []},
      "COOLING": {"score": 88.5, "status": "NORMAL", "degrading_factors": []}
    },
    "diagnostic_summary": "All monitored propulsion subsystems operating within certified flight boundaries.",
    "recommended_action": "Continue standard flight operations."
  },
  "active_hypotheses": [],
  "active_alerts": []
}
```

#### B. `GET /api/v1/diagnostics/history`
Returns historical health assessments for plotting time-series health curves.
- **Query Params:** `engine_id` (str), `limit` (int, default: 100)

#### C. `GET /api/v1/diagnostics/hypotheses`
Returns all active and evolving diagnostic hypotheses.
- **Query Params:** `engine_id` (str)

#### D. `GET /api/v1/diagnostics/alerts`
Returns open diagnostic alerts requiring pilot or operator awareness.

#### E. `POST /api/v1/diagnostics/alerts/{alert_id}/acknowledge`
Allows an operator to acknowledge an active alert.

#### F. `GET /api/v1/diagnostics/taxonomy`
Returns the certified fault taxonomy catalog.

#### G. `GET /api/v1/diagnostics/explain/{engine_id}`
Returns human-readable narrative and evidence breakdown.

#### H. `POST /api/v1/diagnostics/evaluate`
Executes an on-demand diagnostic evaluation for a provided telemetry state.

---

### 3. Implementation Reference

The API endpoints are implemented in [backend/app/api/v1/diagnostics.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/diagnostics.py) and registered in [backend/app/api/v1/__init__.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/__init__.py).
