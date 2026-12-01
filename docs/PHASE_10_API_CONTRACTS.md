# PROJECT SPECTAR — ENGINEERING SPECIFICATION
## Phase 10 REST API Contracts & Endpoint Definitions
**Document ID:** `SPEC-DOC-156`  
**Classification:** Backend Software Engineering & API Architecture  
**Subsystem:** Backend API (`backend/app/api/v1/mission.py`)  
**Target Powerplant:** Austro Engine E4P / AE330 MALE UAV Propulsion System  
**Date:** November 17, 2026  
**Status:** COMPLETE / APPROVED / VERIFIED  

---

### 1. Overview and Route Mounting

All Phase 10 API endpoints are mounted under `/api/v1/mission` via FastAPI in `backend/app/api/v1/mission.py` and aggregated in `backend/app/api/v1/__init__.py`.

### 2. Endpoint Specification

#### 2.1 `GET /api/v1/mission/profiles`
- **Description:** Lists all available mission profiles configured in the system.
- **Response (200 OK):**
  ```json
  {
    "status": "SUCCESS",
    "count": 2,
    "profiles": [ ... ]
  }
  ```

#### 2.2 `GET /api/v1/mission/profiles/{mission_id}`
- **Description:** Retrieves full JSON specification for a specific mission profile.
- **Response (200 OK):** Profile object with segments and platform specs.
- **Errors:** 404 Not Found if profile does not exist.

#### 2.3 `POST /api/v1/mission/profiles`
- **Description:** Registers a new or updated mission profile. Enforces schema validation.
- **Request Body:** JSON representation of `MissionProfile`.
- **Response (201 Created):** Registration confirmation.
- **Errors:** 422 Unprocessable Entity if profile fails validation.

#### 2.4 `POST /api/v1/mission/assess`
- **Description:** Evaluates mission feasibility, operational risk, segment power margins, and uncertainty bounds against current engine health and diagnostics.
- **Request Body:**
  ```json
  {
    "mission_id": "MALE_UAV_PATROL_01",
    "engine_id": "AE330_TEST_01",
    "timestamp": 120.0,
    "current_fuel_flow_lph": 24.5,
    "total_fuel_consumed_l": 18.2,
    "degraded_sensors": ["SENS_COOL_01"],
    "dataset_domain": "AERO_PISTON"
  }
  ```
- **Response (200 OK):** Full `MissionAssessmentResult` object.

#### 2.5 `GET /api/v1/mission/latest`
- **Description:** Retrieves the latest mission assessment for a given mission ID.
- **Query Params:** `mission_id` (default `"MALE_UAV_PATROL_01"`), `engine_id` (default `"AE330_TEST_01"`).
- **Response (200 OK):** Latest assessment dictionary.

#### 2.6 `GET /api/v1/mission/risk-contributors`
- **Description:** Retrieves current operational risk category, score, structured contributors, and constraints.
- **Response (200 OK):** Risk analysis dictionary.

#### 2.7 `POST /api/v1/mission/fuel-analysis`
- **Description:** Computes numerical fuel consumption integration and remaining endurance estimates.
- **Request Body:** `flow_rates_lph`, `time_points_s`, `initial_fuel_l`, `burn_rate_lph`, etc.
- **Response (200 OK):** Integrated liters, kilograms, and endurance results.

#### 2.8 `POST /api/v1/mission/power-margin`
- **Description:** Computes absolute and relative engine power margins accounting for altitude, ambient temperature lapse, and health derating.
- **Request Body:** `required_power_kw`, `altitude_m`, `ambient_temp_c`, `power_derating_fraction`.
- **Response (200 OK):** Power margin analysis dictionary.

#### 2.9 `POST /api/v1/mission/scenarios/compare`
- **Description:** Runs multi-scenario comparative evaluation across baseline, thermal deviation, oil emergency, and sensor starvation scenarios.
- **Request Body:** `mission_id`, `scenario_ids`.
- **Response (200 OK):** Scenario comparison matrix.

#### 2.10 `GET /api/v1/mission/report/{mission_id}`
- **Description:** Generates structured 6-section mission report.
- **Response (200 OK):** Complete `MissionReport` dictionary with markdown and structured data.

### 3. Implementation References
- Router: [mission.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/mission.py)
- Router Aggregator: [__init__.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/__init__.py)
