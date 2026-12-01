# PROJECT SPECTAR — SPEC-DOC-113
## Telemetry Event Foundation, Severity Levels and Audit Logging
**Document ID:** SPEC-DOC-113  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Event Architecture & System Audit Specification  
**Author:** Backend Systems Engineer & Systems Reliability Specialist

---

### 1. Executive Summary

A real-time telemetry pipeline must provide clear observability into internal system actions, quality degradations, backpressure warnings, and diagnostic findings.

`SPEC-DOC-113` specifies the event foundation for Project SPECTAR, implemented in [telemetry/events/event_schema.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/events/event_schema.py), [telemetry/events/event_manager.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/events/event_manager.py), and [telemetry/storage/event_repository.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/storage/event_repository.py).

---

### 2. Event Severity Taxonomy

Telemetry events are categorized into four standard severity levels:

| Severity Level | Color Code | Operational Meaning | System Response |
| :--- | :---: | :--- | :--- |
| **`INFO`** | Blue | Normal operational transition (e.g., packet ingested, twin updated). | Logged to database; surfaced in status stream. |
| **`WARNING`** | Amber | Non-critical anomaly (e.g., rate-of-change spike, queue occupancy > 80%). | Operator notified; fallback logic activated. |
| **`ERROR`** | Red | Ingestion failure, physical boundary breach, or model exception. | Immediate operator advisory; corrupted frame discarded. |
| **`CRITICAL`**| Magenta | Severe engine over-temperature, loss of oil pressure, or FADEC disconnect.| Emergency RTB advisory triggered; incident log locked. |

---

### 3. Event Types Catalog

| Event Type Identifier | Subsystem | Description |
| :--- | :--- | :--- |
| `TELEMETRY_INGESTED` | INGESTION | Raw datagram successfully parsed and normalized. |
| `TELEMETRY_REJECTED` | INGESTION | Datagram rejected due to schema, unit, or NaN breach. |
| `TIME_REVERSAL_DETECTED`| TIMING | Negative timestamp step detected and discarded. |
| `SENSOR_OUT_OF_BOUNDS` | QUALITY | Physical plausibility limits breached on a specific channel. |
| `SENSOR_FROZEN` | QUALITY | Transducer freeze or ADC lockup detected. |
| `SENSOR_SPIKE_DETECTED` | QUALITY | Physically impossible rate-of-change spike detected. |
| `QUEUE_BACKPRESSURE_ACTIVE`| STREAMING | Buffer occupancy exceeded 80% capacity limit. |
| `TWIN_STATE_UPDATED` | TWIN | Physics digital twin successfully stepped to next version. |
| `TWIN_STATE_INVALID` | TWIN | Observer update failed or yielded non-physical state. |
| `RESIDUAL_BREACH` | RESIDUAL | Innovation residual exceeded 3-sigma envelope. |
| `AI_INFERENCE_COMPLETED` | AI | Machine learning model successfully executed task. |
| `AI_INFERENCE_FAILED` | AI | ML prediction exception or contract breach. |

---

### 4. Database Event Schema & REST Querying

Events are persisted in SQLite table `telemetry_events`:
```sql
CREATE TABLE IF NOT EXISTS telemetry_events (
    event_id TEXT PRIMARY KEY,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    timestamp REAL NOT NULL,
    source_mode TEXT NOT NULL,
    subsystem TEXT NOT NULL,
    message TEXT NOT NULL,
    engine_id TEXT NOT NULL,
    channel TEXT,
    details_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```
Clients retrieve recent events via `GET /api/v1/telemetry/events?limit=50&severity=WARNING`.
