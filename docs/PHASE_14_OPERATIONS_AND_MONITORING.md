# PROJECT SPECTAR — PHASE 14 SPECIFICATION DOCUMENT
## Document Identifier: `SPEC-DOC-223`
## Title: Operational Visibility, Structured Logging & Runtime Observability
## Classification: SENSITIVE AEROSPACE EMBEDDED SYSTEM PROTOTYPE — SIH26054
## Version: 1.0.0
## Date: 2026-11-18
## Author: Senior DevOps Architect & Systems Integration Lead, PROJECT SPECTAR

---

### Executive Summary

This document specifies the operational observability architecture, structured JSON logging schemas, correlation ID propagation, and telemetry diagnostics monitoring for PROJECT SPECTAR. The protocol enables high-fidelity auditability across all digital twin iterations, ML inference passes, diagnostic evidence evaluations, and operator interactions.

---

### 1. Structured JSON Logging Format

All application log records are emitted as structured JSON lines to both `stdout` and persistent files in `logs/`:

```json
{
  "timestamp": "2026-11-18T09:05:19.555106+00:00",
  "level": "INFO",
  "logger": "spectar.api",
  "message": "GET /health -> 200 (2.86ms)",
  "module": "correlation",
  "line": 32,
  "pid": 3710,
  "request_id": "1b826492-3b11-4c28-9853-deb7b9f8558c",
  "subsystem": "HTTP",
  "details": {
    "method": "GET",
    "path": "/health",
    "status": 200,
    "duration_ms": 2.86
  }
}
```

#### Mandatory JSON Schema Fields:
- `timestamp`: ISO-8601 UTC timestamp with microsecond resolution.
- `level`: Severity threshold (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`).
- `logger`: Internal module hierarchy (`spectar.api`, `spectar.db`, `spectar.twin`, `spectar.diag`).
- `message`: Human-readable summary of the recorded event.
- `request_id`: UUIDv4 correlation identifier linking HTTP requests to database queries and AI predictions.
- `subsystem`: Subsystem classification (`CORE`, `HTTP`, `DATABASE`, `TWIN`, `TELEMETRY`, `VOICE`, `MISSION`).
- `details`: Context-specific key-value telemetry or diagnostic metrics.

---

### 2. Request Correlation & Distributed Tracing

Each incoming HTTP request or WebSocket connection is assigned a unique `X-Request-ID`:
1. If the client includes an existing `X-Request-ID` header, the gateway propagates it across all downstream loggers.
2. If omitted, `CorrelationIdMiddleware` generates a fresh UUIDv4.
3. Every response payload returns the `X-Request-ID` and measured execution duration `X-Response-Time-Ms`.

---

### 3. Logged Critical Operational Events

| Event Category | Logged Fields | Trigger Condition |
| :--- | :--- | :--- |
| **System Startup** | `version`, `target_engine`, `database_path` | Application lifespan start |
| **System Shutdown** | `active_sessions`, `duration_uptime` | Clean termination signal (SIGINT/SIGTERM) |
| **Sensor Dropout** | `sensor_name`, `dropout_duration_s`, `stale_timeout` | Sensor data exceeds 2.0s without tick |
| **Anomaly Detection** | `model_type`, `anomaly_score`, `threshold` | Reconstruction error exceeds statistical limit |
| **Fault Hypothesis** | `fault_code`, `confidence_ds`, `contributing_sensors` | Dempster-Shafer mass assignment threshold |
| **Mission RTB Trigger**| `reason`, `feasibility_score`, `power_margin_kw` | Feasibility $< 60.0$ or reserve fuel violated |
| **Database Failure** | `error_type`, `query_snippet`, `retry_count` | Transient locking or file I/O error |
| **Voice Command** | `intent`, `staged_action`, `confirmed_status` | Natural-language query execution |

---

### 4. Operational Status Dashboard

Operators can monitor real-time system health either via the GCS UI top-bar indicator or directly via the health probe:
- **Green (Nominal):** All 5 subsystems reporting `READY` / `OK`, database responsive, twin state synchronized.
- **Amber (Advisory / Degraded):** High telemetry latency, sensor dropout watchdog active, or database in read-only fallback.
- **Red (Critical):** Database disconnection, unhandled runtime exception, or twin divergence.
