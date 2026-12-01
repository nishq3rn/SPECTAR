# PROJECT SPECTAR — SPEC-DOC-115
## REST and Replay API Contracts Specification
**Document ID:** SPEC-DOC-115  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** API Specification & Integration Contract  
**Author:** Backend Systems Engineer & Systems Architect

---

### 1. Executive Summary

`SPEC-DOC-115` documents the official REST API contracts for the Project SPECTAR telemetry and replay endpoints mounted under `/api/v1`. These routes provide the definitive integration surface for flight simulators, external telemetry bridges, and the Phase 10 frontend dashboard.

Implemented route modules:
- [backend/app/api/v1/telemetry.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/telemetry.py)
- [backend/app/api/v1/replay.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/backend/app/api/v1/replay.py)

---

### 2. Telemetry Endpoints (`/api/v1/telemetry`)

#### 2.1 `POST /api/v1/telemetry/ingest`
- **Description:** Ingests a single telemetry observation packet.
- **Request Body:**
  ```json
  {
    "message_id": "OBS_001",
    "source_id": "REST_CLIENT",
    "source_mode": "live",
    "timestamp": 1700000000.125,
    "engine_id": "AE330_UAV_001",
    "sequence_number": 1,
    "payload": {
      "engine_speed_rpm": 2150.0,
      "manifold_pressure_bar": 1.25,
      "oil_pressure_bar": 4.5
    }
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "status": "success",
    "message_id": "OBS_001",
    "timestamp": 1700000000.125,
    "source_mode": "live",
    "warnings": [],
    "twin_updated": true,
    "health_index": 98.5
  }
  ```

#### 2.2 `GET /api/v1/telemetry/latest`
- **Description:** Returns the latest digital-twin state snapshot, innovation residuals, and health index.
- **Response (200 OK):**
  ```json
  {
    "status": "active",
    "state_version": 42,
    "timestamp": 1700000000.125,
    "health_index": 98.5,
    "diagnostic_advisory": "Nominal",
    "is_valid": true,
    "state_vector": { "engine_speed_rpm": 2150.0, "manifold_pressure_bar": 1.25 },
    "residuals": { "engine_speed_rpm": 5.0 },
    "z_scores": { "engine_speed_rpm": 0.15 }
  }
  ```

#### 2.3 `GET /api/v1/telemetry/sensors`
- **Description:** Returns active canonical sensor registry, valid ranges, and units.

#### 2.4 `GET /api/v1/telemetry/status`
- **Description:** Returns streaming processor queue depth, backpressure state, and live gateway status.

---

### 3. Replay Endpoints (`/api/v1/replay`)

| Method | Endpoint | Description | Request Body Parameters |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/replay/start` | Starts replay from dataset or scenario. | `dataset_path`, `speed_multiplier`, `engine_id` |
| `POST` | `/api/v1/replay/step` | Advances replay by 1 observation step. | None |
| `POST` | `/api/v1/replay/pause` | Pauses active replay playback. | None |
| `POST` | `/api/v1/replay/resume`| Resumes paused playback. | None |
| `POST` | `/api/v1/replay/stop` | Stops playback and resets cursor. | None |
| `POST` | `/api/v1/replay/seek` | Repositions cursor to row index. | `{"index": 150}` |
| `POST` | `/api/v1/replay/speed`| Updates speed multiplier (0.1x to 100x). | `{"speed_multiplier": 2.0}` |
| `GET` | `/api/v1/replay/status`| Returns current playback progress. | None |
