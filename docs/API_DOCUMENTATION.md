# PROJECT SPECTAR — REST API SPECIFICATION
## Document Identifier: `API_DOCUMENTATION.md`
## Title: Complete REST & WebSocket Interface Specification
## Base URL: `http://localhost:8000/api/v1`
## Specification Standard: OpenAPI 3.1.0 / Pydantic v2
## Target Powerplant: Austro Engine E4P / AE330 (EASA TCDS E.200 Issue 12)
## Version: 1.0.0
## Date: 2026-11-18

---

### Overview & Security Context

The SPECTAR Gateway exposes a high-performance, asynchronous REST API coupled with WebSocket telemetry streaming. All routes are versioned under `/api/v1`, accept and return standard `application/json`, propagate correlation identifiers via `X-Request-ID`, and report processing latency via `X-Response-Time-Ms`.

---

### Summary of Operational Routes

| Method | Endpoint | Subsystem | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Core | Root container liveness & health probe |
| `GET` | `/api/v1/health` | Core | Full system health & subsystem readiness probe |
| `GET` | `/api/v1/system` | System | Engine configuration & regulatory certification |
| `GET` | `/api/v1/datasets` | Data | Catalog of registered flight manifests |
| `GET` | `/api/v1/datasets/{id}` | Data | Detailed metadata for specific flight log |
| `GET` | `/api/v1/telemetry/latest` | Telemetry | Instantaneous 10 Hz telemetry state vector |
| `GET` | `/api/v1/telemetry/status` | Telemetry | Ingestion buffer capacity and packet metrics |
| `GET` | `/api/v1/telemetry/history` | Telemetry | Sliding window buffer trajectory slice |
| `GET` | `/api/v1/telemetry/events` | Telemetry | Discrete engine operational event logs |
| `POST` | `/api/v1/telemetry/replay/start` | Telemetry | Launch deterministic flight log replay |
| `GET` | `/api/v1/telemetry/replay/progress` | Telemetry | Query active replay playback status |
| `POST` | `/api/v1/telemetry/replay/stop` | Telemetry | Halt active replay playback |
| `POST` | `/api/v1/telemetry/reset` | Telemetry | Flush ring buffer and reset twin state |
| `GET` | `/api/v1/diagnostics/latest` | Diagnostics | Composite Health Index & active hypotheses |
| `GET` | `/api/v1/diagnostics/history` | Diagnostics | Historical health score progression |
| `GET` | `/api/v1/diagnostics/taxonomy` | Diagnostics | Certified 5-class fault failure taxonomy |
| `POST`| `/api/v1/diagnostics/alert/acknowledge`| Diagnostics | Acknowledge active diagnostic alarm |
| `GET` | `/api/v1/diagnostics/explain` | Diagnostics | Evidence trace and contributing residuals |
| `GET` | `/api/v1/mission/profiles` | Mission | Catalog of MALE UAV flight profiles |
| `GET` | `/api/v1/mission/assessment/latest`| Mission | Instantaneous feasibility & power margin |
| `GET` | `/api/v1/mission/risk/contributors`| Mission | Ranked operational risk contributors |
| `GET` | `/api/v1/mission/scenarios/compare`| Mission | Multi-scenario contingency comparison |
| `GET` | `/api/v1/mission/report` | Mission | Formatted 6-section debrief report |
| `POST`| `/api/v1/voice/query` | Voice | Execute natural-language operator query |
| `GET` | `/api/v1/voice/status` | Voice | Status of NLP intent engine & staged commands |

---

### 1. Health & System Routes

#### `GET /health` and `GET /api/v1/health`
- **Description:** Evaluates real-time health across application core, operational database, and digital twin model subsystem.
- **Query Parameters:** None.
- **Success Response (200 OK):**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "development",
  "database": {
    "is_healthy": true,
    "path": "./data/spectar.db",
    "table_count": 14,
    "latency_ms": 0.42
  },
  "twin_engine": {
    "target_model": "AUSTRO_E4P_AE330",
    "certified_tcds": "EASA.E.200 Issue 12",
    "state": "INITIALIZED",
    "sync_quality_pct": 100.0
  },
  "subsystems": {
    "database_sqlite": "OK",
    "physics_twin": "READY",
    "telemetry_streamer": "READY",
    "diagnostic_ai": "STANDBY",
    "mission_reliability": "READY"
  }
}
```

#### `GET /api/v1/system`
- **Description:** Returns target engine specifications, certified operating limits, and software build metadata.
- **Success Response (200 OK):**
```json
{
  "system_name": "Project SPECTAR",
  "version": "1.0.0",
  "target_engine": {
    "model": "AUSTRO_E4P_AE330",
    "tcds": "EASA.E.200 Issue 12",
    "configuration": "Inline 4-Cylinder, 4-Stroke, Common-Rail Diesel",
    "displacement_cm3": 1991,
    "rated_power_hp": 180.0,
    "takeoff_power_kw": 132.5,
    "max_rpm": 3880
  },
  "deployment_mode": "PROTOTYPE_LAB_VALIDATED"
}
```

---

### 2. Telemetry Streaming Routes

#### `GET /api/v1/telemetry/latest`
- **Description:** Returns the most recent synchronized telemetry frame and digital twin state estimation.
- **Success Response (200 OK):**
```json
{
  "frame_id": 14820,
  "timestamp": 1731920400.12,
  "source_mode": "REPLAY",
  "state_vector": {
    "engine_speed_rpm": 2100.4,
    "manifold_pressure_bar": 1.28,
    "fuel_mass_flow_kgh": 24.2,
    "cylinder_head_temperature_c": 138.5,
    "coolant_temperature_c": 86.2,
    "oil_temperature_c": 94.1,
    "oil_pressure_bar": 4.5,
    "rail_pressure_bar": 1450.0,
    "vibration_rms_g": 1.82
  },
  "twin_estimated_torque_nm": 485.2,
  "data_quality": "NOMINAL",
  "health_index": 0.984
}
```

#### `POST /api/v1/telemetry/replay/start`
- **Description:** Begins deterministic time-stamped playback of an archived flight log.
- **Request Body:**
```json
{
  "dataset_id": "flight_male_patrol_normal",
  "speed_multiplier": 1.0,
  "loop": true
}
```
- **Success Response (200 OK):**
```json
{
  "status": "STARTED",
  "dataset_id": "flight_male_patrol_normal",
  "total_frames": 3600,
  "playback_speed": 1.0
}
```

---

### 3. Diagnostics & AI Assessment Routes

#### `GET /api/v1/diagnostics/latest`
- **Description:** Returns the latest multi-source diagnostic assessment, active fault hypotheses, and Composite Health Index (EHI).
- **Query Parameters:** `engine_id` (default: `AE330_UAV_001`).
- **Success Response (200 OK):**
```json
{
  "assessment": {
    "engine_id": "AE330_UAV_001",
    "timestamp": 1731920400.15,
    "composite_ehi": 98.4,
    "health_category": "OPTIMAL",
    "ehi_velocity": -0.002,
    "evidence_quality": "HIGH"
  },
  "active_hypotheses": [],
  "active_alerts": []
}
```

#### `GET /api/v1/diagnostics/explain`
- **Description:** Returns mathematical evidence traceability linking active fault hypotheses to observed digital twin residuals and model confidence scores.
- **Success Response (200 OK):**
```json
{
  "engine_id": "AE330_UAV_001",
  "explanation": "All physical innovation residuals (MAP: +0.02 bar, CHT: -1.2°C, Rail Pressure: +8 bar) are within nominal ±1.5σ statistical tolerance bands. No active fault hypotheses meet the Dempster-Shafer confirmation threshold (0.65). Composite EHI stands at 98.4% (Optimal)."
}
```

---

### 4. Mission Reliability Routes

#### `GET /api/v1/mission/assessment/latest`
- **Description:** Computes real-time mission feasibility, altitude power margin, fuel endurance, and RTB advisories.
- **Query Parameters:** `mission_id` (default: `MALE_UAV_PATROL_01`), `engine_id` (default: `AE330_UAV_001`).
- **Success Response (200 OK):**
```json
{
  "assessment": {
    "mission_id": "MALE_UAV_PATROL_01",
    "overall_status": "GO",
    "feasibility_score": 94.2,
    "power_margin": {
      "required_kw": 85.0,
      "available_kw": 112.0,
      "surplus_kw": 27.0,
      "margin_pct": 31.8
    },
    "endurance": {
      "usable_fuel_liters": 120.0,
      "burn_rate_l_per_h": 24.2,
      "projected_endurance_hours": 5.8,
      "reserve_margin_liters": 18.4,
      "reserve_protected": true
    },
    "recommended_action": "CONTINUE_MISSION"
  }
}
```

---

### 5. Voice Interface Routes

#### `POST /api/v1/voice/query`
- **Description:** Evaluates a natural-language query or operational voice command against the deterministic intent classifier.
- **Request Body:**
```json
{
  "query": "What is the current RPM?"
}
```
- **Success Response (200 OK):**
```json
{
  "status": "SUCCESS",
  "result": {
    "intent": "QUERY_SENSOR_VALUE",
    "spoken_response": "The current engine speed is 2100 RPM, which is within nominal cruise limits.",
    "is_confirmation_required": false,
    "confidence": 0.98,
    "data": {
      "parameter": "engine_speed_rpm",
      "value": 2100.4,
      "unit": "RPM"
    }
  }
}
```

---

### 6. Standard Error Response Schema

All API error conditions return standard HTTP error status codes ($400, 404, 422, 500, 503$) with a consistent schema:

```json
{
  "error": {
    "category": "NOT_FOUND",
    "message": "Mission profile 'UNKNOWN_MISSION' not found in registry",
    "timestamp": "2026-11-18T09:12:00.000Z",
    "request_id": "f8a92b10-6c23-45a8-9d21-48201fa89123",
    "is_recoverable": true
  }
}
```
