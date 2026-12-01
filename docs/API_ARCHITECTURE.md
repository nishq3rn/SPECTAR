# PROJECT SPECTAR: API ARCHITECTURE & COMMUNICATION PROTOCOLS

**Document ID:** SPECTAR-DOC-007  
**Phase:** Phase 0 (Problem Understanding, Requirements & System Architecture)  
**Classification:** Interface Control Document (ICD)  
**Revision:** 1.0.0  
**Date:** November 2026  

---

## 1. Interface Overview & Communication Philosophy

Project SPECTAR employs a dual-channel communication architecture connecting the FastAPI backend service with the React Ground Control Station (GCS) and external telemetry feeds:
1. **Synchronous REST API (HTTP/JSON):** Designed according to OpenAPI 3.1 specifications for state initialization, historical queries, dataset exploration, offline model benchmarks, and mission planning.
2. **Asynchronous WebSocket Channel (`ws://`):** High-frequency full-duplex conduit for 1–10 Hz real-time telemetry streaming, synchronized digital twin expectation delivery, instantaneous alarm broadcasting, and low-latency operator commands.

```mermaid
sequenceDiagram
    autonumber
    participant UI as GCS Frontend (React 19)
    participant WS as WebSocket Hub (/ws/telemetry)
    participant REST as FastAPI REST Gateway (/api/v1)
    participant Twin as Twin & AI Inference Core

    UI->>REST: GET /api/v1/datasets (Fetch Catalog)
    REST-->>UI: Return Dataset Metadata & Available Scenarios
    UI->>REST: POST /api/v1/telemetry/replay/start (Scenario: High Vibration, Speed: 1.0x)
    REST-->>UI: Session Created [session_id: "sess_a89f"]
    UI->>WS: Connect ws://localhost:8000/ws/telemetry/sess_a89f
    WS-->>UI: Connection Handshake Accepted [10 Hz tick rate]

    loop Telemetry Stream (Every 100ms)
        Twin->>WS: TelemetryFrame [Measured, Physics State, Residuals, AI Score, RTB Level]
        WS-->>UI: Downstream JSON Frame
        UI->>UI: Update Gauges, 3D Engine Heatmap, Multi-Channel Strips
    end

    opt Operator Action (Inject Fault)
        UI->>WS: Upstream Command {"action": "inject_fault", "fault": "injector_coking", "severity": 0.4}
        WS->>Twin: Apply Parameter Perturbation
        Twin-->>WS: Emit Instant AlertFrame [Level: CAUTION, Hypothesis: INJECTOR_3_COKING]
        WS-->>UI: Broadcast Alert
    end
```

---

## 2. REST API Specification (OpenAPI 3.1)

Base URL: `http://localhost:8000/api/v1`

### 2.1 System & Environment Endpoints

#### `GET /health`
- **Purpose:** Verifies backend liveness, active worker status, process memory, and digital twin health.
- **Response `200 OK`:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "timestamp": "2026-11-16T14:45:00.120Z",
  "active_sessions": 1,
  "twin_engine": {
    "target_model": "AUSTRO_E4P_AE330",
    "certified_tcds": "EASA.E.200 Issue 12",
    "state": "SYNCHRONIZED",
    "sync_quality_pct": 99.4
  },
  "subsystems": {
    "physics_model": "OK",
    "anomaly_detector": "OK",
    "fault_classifier": "OK",
    "mission_reliability": "OK"
  }
}
```

#### `GET /system/info`
- **Purpose:** Returns comprehensive system metadata, loaded model versions, and engine specification parameters.

---

### 2.2 Dataset Registry & Ingestion Endpoints

#### `GET /datasets`
- **Purpose:** Retrieves the inventory of registered datasets, file locations, sample frequencies, and domain tags.
- **Response `200 OK`:**
```json
[
  {
    "dataset_id": "NGAFID_GA",
    "name": "NGAFID Aviation Maintenance Flight Archive",
    "domain": "TIER_1_MEASURED",
    "files_count": 401,
    "records_count": 28935,
    "format": "PARQUET",
    "engine_type": "AERO_PISTON_GA",
    "available_channels": ["RPM", "CHT1..4", "EGT1..4", "OilT", "OilP", "FFlow", "OAT", "AltMSL"]
  },
  {
    "dataset_id": "LIU_ICE_BENCHMARK",
    "name": "Linköping IC Engine Fault Benchmark",
    "domain": "TIER_2_GROUND_BENCH",
    "files_count": 61,
    "format": "CSV",
    "engine_type": "TURBO_IC_BENCH",
    "calibrated_faults": ["sensor_gain_pic", "sensor_gain_pim", "manifold_leak_4mm"]
  }
]
```

#### `POST /datasets/ingest`
- **Purpose:** Registers and validates an external telemetry file or batch.
- **Request Body:**
```json
{
  "file_path": "all_flights/one_parq/part.384.parquet",
  "source_name": "NGAFID_GA_P384",
  "engine_type": "AERO_PISTON_GA",
  "target_sampling_hz": 1.0
}
```

---

### 2.3 Telemetry Replay & Simulation Control Endpoints

#### `GET /telemetry/scenarios`
- **Purpose:** Lists available flight replay scenarios with duration and pre-programmed fault events.
- **Response `200 OK`:**
```json
[
  {"scenario_id": "normal_cruise", "duration_s": 1510, "fault_type": "none", "description": "Nominal flight profile across 8 flight phases"},
  {"scenario_id": "misfire_event", "duration_s": 1510, "fault_type": "misfire", "description": "Intermittent spark/combustion failure on cylinder 3"},
  {"scenario_id": "high_vibration", "duration_s": 1510, "fault_type": "high_vibration", "description": "Progressive mechanical imbalance on crankshaft"},
  {"scenario_id": "low_oil_pressure", "duration_s": 1510, "fault_type": "low_oil_pressure", "description": "Oil pump pressure relief valve sticking"},
  {"scenario_id": "overheating", "duration_s": 1510, "fault_type": "overheating", "description": "Cooling radiator air duct restriction"}
]
```

#### `POST /telemetry/replay/start`
- **Purpose:** Initializes an active telemetry streaming session.
- **Request Body:**
```json
{
  "scenario_id": "low_oil_pressure",
  "speed_multiplier": 1.0,
  "loop": true,
  "start_tick": 0
}
```
- **Response `201 Created`:** `{"session_id": "sess_low_oil_902a", "status": "READY"}`

#### `POST /telemetry/replay/control`
- **Purpose:** Adjusts active playback state (play, pause, step, seek).
- **Request Body:**
```json
{
  "session_id": "sess_low_oil_902a",
  "action": "pause"
}
```

#### `POST /telemetry/inject_fault`
- **Purpose:** Injects a dynamic physical degradation or sensor fault into an active session.
- **Request Body:**
```json
{
  "session_id": "sess_low_oil_902a",
  "fault_type": "injector_coking",
  "target_component": "cylinder_3",
  "severity": 0.45,
  "onset_duration_s": 30.0
}
```

---

### 2.4 Digital Twin State & Diagnostic Endpoints

#### `GET /twin/state`
- **Purpose:** Retrieves instantaneous snapshot of measured telemetry, physics expectations, and residuals.
- **Response `200 OK`:**
```json
{
  "timestamp": "2026-11-16T14:45:12.000Z",
  "flight_phase": "CRUISE_LOITER",
  "environmental_state": {
    "pressure_alt_ft": 22400.0,
    "ambient_temp_c": -29.5,
    "ambient_press_hpa": 420.2,
    "ias_kts": 105.0
  },
  "measured": {
    "rpm": 3720.0,
    "map_kpa": 165.2,
    "cht_1": 138.4,
    "cht_2": 139.1,
    "cht_3": 154.8,
    "cht_4": 138.9,
    "egt_3": 745.0,
    "oil_press_bar": 4.2,
    "oil_temp_c": 94.2,
    "fuel_flow_l_h": 18.5,
    "vibration_g": 0.32
  },
  "physics_expected": {
    "rpm": 3720.0,
    "map_kpa": 165.0,
    "cht_1": 137.5,
    "cht_2": 137.5,
    "cht_3": 137.5,
    "cht_4": 137.5,
    "egt_3": 780.0,
    "oil_press_bar": 4.3,
    "oil_temp_c": 93.8,
    "fuel_flow_l_h": 19.8
  },
  "residuals": {
    "cht_3_degc": 17.3,
    "egt_3_degc": -35.0,
    "fuel_flow_l_h": -1.3
  },
  "z_scores": {
    "cht_3": 4.12,
    "egt_3": -2.85,
    "fuel_flow": -1.95
  }
}
```

#### `GET /diagnostics/analysis`
- **Purpose:** Outputs the complete AI diagnostic report including anomaly score, classification, and feature attribution.
- **Response `200 OK`:**
```json
{
  "anomaly_score": 0.884,
  "status_level": "CAUTION",
  "top_hypothesis": "INJECTOR_3_COKING",
  "classification_probabilities": {
    "NORMAL": 0.032,
    "INJECTOR_COKING": 0.845,
    "COMPRESSION_LOSS": 0.081,
    "COOLING_DEGRADATION": 0.024,
    "OIL_PRESSURE_LOSS": 0.018
  },
  "feature_attribution": [
    {"sensor": "cht_3", "contribution_pct": 46.2, "direction": "POSITIVE_DRIFT"},
    {"sensor": "egt_3", "contribution_pct": 31.8, "direction": "NEGATIVE_DRIFT"},
    {"sensor": "fuel_flow", "contribution_pct": 14.5, "direction": "NEGATIVE_DRIFT"}
  ],
  "prognostics": {
    "rul_hours": 14.2,
    "rul_confidence_lower_90": 11.5,
    "rul_confidence_upper_90": 17.8,
    "degradation_rate_per_hour": 0.038
  }
}
```

---

### 2.5 Mission Reliability & RTB Endpoints

#### `GET /mission/reliability`
- **Purpose:** Returns mission risk metrics, degraded operational ceilings, and return-to-base advisories.
- **Response `200 OK`:**
```json
{
  "composite_health_index": 71.4,
  "rtb_alert_level": "LEVEL_2_CAUTION",
  "operational_impact": {
    "power_reduction_pct": 8.5,
    "max_available_power_hp": 164.7,
    "nominal_service_ceiling_ft": 30000,
    "degraded_service_ceiling_ft": 24500,
    "remaining_safe_endurance_hours": 9.5
  },
  "action_advisory": "Cylinder 3 injector restriction detected. Restrict maximum throttle demand to 80% to avoid thermal runaway. Abort high-altitude climb beyond FL240. Prepare planned divert if CHT 3 exceeds 165°C."
}
```

---

### 2.6 SPECTAR Voice Assistant Endpoint

#### `POST /assistant/query`
- **Purpose:** Processes natural language or spoken queries against real-time telemetry and twin state.
- **Request Body:**
```json
{
  "query_text": "SPECTAR, what is the current temperature on cylinder 3?",
  "include_audio_response": false
}
```
- **Response `200 OK`:**
```json
{
  "transcript": "SPECTAR, what is the current temperature on cylinder 3?",
  "intent": "QUERY_SENSOR_STATE",
  "target_channel": "cht_3",
  "text_response": "Cylinder 3 head temperature is currently reading 154.8 degrees Celsius, which is 17.3 degrees above physical expectation with a positive z-score of 4.12. This indicates localized combustion coking.",
  "telemetry_attachment": {
    "sensor": "cht_3",
    "value": 154.8,
    "unit": "°C",
    "expected": 137.5,
    "status": "CAUTION"
  }
}
```

---

## 3. Real-Time WebSocket Streaming Protocol

### 3.1 Connection Handshake & Lifecycle
- **Endpoint:** `ws://localhost:8000/ws/telemetry/{session_id}`
- **Subprotocol:** `json.spectar.v1`
- **Heartbeat:** Ping/Pong every 15 seconds. If pong is missed within 5 seconds, client reconnects with exponential backoff.

### 3.2 Downstream Frame Specification (Server to Client)
Sent at 10 Hz (every 100 ms):
```json
{
  "type": "TELEMETRY_FRAME",
  "session_id": "sess_low_oil_902a",
  "tick": 452,
  "timestamp": "2026-11-16T14:45:12.200Z",
  "flight_phase": "CRUISE_LOITER",
  "telemetry": {
    "rpm": 3720.0,
    "map": 165.2,
    "cht": [138.4, 139.1, 154.8, 138.9],
    "egt": [785.0, 782.0, 745.0, 784.0],
    "oil_p": 4.2,
    "oil_t": 94.2,
    "ff": 18.5,
    "vib": 0.32,
    "alt": 22400.0,
    "speed": 105.0
  },
  "twin": {
    "sync_quality": 99.4,
    "cht_expected": 137.5,
    "residuals": {"cht_3": 17.3, "egt_3": -35.0},
    "z_scores": {"cht_3": 4.12, "egt_3": -2.85}
  },
  "diagnostics": {
    "anomaly_score": 0.884,
    "health_index": 71.4,
    "rtb_level": "CAUTION",
    "active_fault": "INJECTOR_3_COKING"
  }
}
```

### 3.3 Upstream Command Specification (Client to Server)
```json
{
  "type": "COMMAND",
  "action": "SEEK",
  "target_tick": 850
}
```

---

## 4. Pydantic v2 Schema Contract Definitions

```python
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum

class FlightPhase(str, Enum):
    START = "START"
    IDLE = "IDLE"
    TAXI = "TAXI"
    TAKEOFF = "TAKEOFF"
    CLIMB = "CLIMB"
    CRUISE_LOITER = "CRUISE_LOITER"
    DESCENT = "DESCENT"
    LANDING = "LANDING"
    SHUTDOWN = "SHUTDOWN"

class RtbAlertLevel(str, Enum):
    NOMINAL = "LEVEL_0_NOMINAL"
    ADVISORY = "LEVEL_1_ADVISORY"
    CAUTION = "LEVEL_2_CAUTION"
    CRITICAL_RTB = "LEVEL_3_CRITICAL_RTB"

class TelemetryPayload(BaseModel):
    timestamp: datetime
    flight_phase: FlightPhase
    rpm: float = Field(ge=0, le=7000)
    throttle_percent: float = Field(ge=0.0, le=100.0)
    map_kpa: float = Field(ge=20.0, le=300.0)
    cht_c: List[float] = Field(min_length=4, max_length=4)
    egt_c: List[float] = Field(min_length=4, max_length=4)
    oil_pressure_bar: float = Field(ge=0.0, le=10.0)
    oil_temperature_c: float = Field(ge=-40.0, le=160.0)
    fuel_flow_l_h: float = Field(ge=0.0, le=80.0)
    vibration_g: float = Field(ge=0.0, le=15.0)
    altitude_ft: float = Field(ge=-1000.0, le=45000.0)
    indicated_airspeed_kts: float = Field(ge=0.0, le=250.0)
    oat_c: float = Field(ge=-70.0, le=60.0)

class TwinStatePayload(BaseModel):
    sync_quality: float = Field(ge=0.0, le=100.0)
    measured_state: Dict[str, float]
    physics_expected_state: Dict[str, float]
    residuals: Dict[str, float]
    z_scores: Dict[str, float]

class DiagnosticPayload(BaseModel):
    anomaly_score: float = Field(ge=0.0, le=1.0)
    composite_health_index: float = Field(ge=0.0, le=100.0)
    rtb_level: RtbAlertLevel
    top_fault_hypothesis: str
    fault_confidence: float = Field(ge=0.0, le=1.0)
    rul_hours_estimate: Optional[float]
    rul_confidence_lower: Optional[float]
    rul_confidence_upper: Optional[float]
```
