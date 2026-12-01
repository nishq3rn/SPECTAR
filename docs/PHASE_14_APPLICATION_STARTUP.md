# PROJECT SPECTAR — PHASE 14 SPECIFICATION DOCUMENT
## Document Identifier: `SPEC-DOC-220`
## Title: Reproducible Application Startup, Lifecycle Management & Health Probes
## Classification: SENSITIVE AEROSPACE EMBEDDED SYSTEM PROTOTYPE — SIH26054
## Version: 1.0.0
## Date: 2026-11-18
## Author: Senior DevOps Architect & Systems Integration Lead, PROJECT SPECTAR

---

### Executive Summary

This specification defines the multi-tier application startup sequence, health monitoring probes, and graceful shutdown handlers for PROJECT SPECTAR. The procedure guarantees that the system never enters an inconsistent, half-initialized state: if any required model artifact, configuration YAML, or database table is missing or corrupted, startup is cleanly aborted with an actionable diagnostic message.

---

### 1. Unified Launch Workflow & Execution Modes

SPECTAR supports two verified execution modes:

```
[Start Request] 
      │
      ▼
[Pre-Flight Audit: validate_environment.py]
      │
      ├─► [Python Dependencies Verified (>=3.10, scikit-learn, fastapi, etc.)]
      ├─► [Configs Verified (9 YAML files in configs/)]
      ├─► [10 AI Models Loaded & Tested (artifacts/models/validated/)]
      ├─► [SQLite Schema Verified (data/spectar.db)]
      └─► [GCS Production Bundle Checked (frontend/dist/)]
      │
      ▼ (All Gates PASS)
[Mode Selection]
      │
      ├── Mode A: Production / Demonstration (Single-Port Gateway)
      │     └── `python3 scripts/start_spectar.py` (or `./scripts/start_spectar.sh`)
      │           Port 8000 serves both REST/WebSocket API and compiled React GCS UI
      │
      └── Mode B: Dual-Process Development (Hot-Reloading)
            └── `./scripts/start_spectar.sh --dev`
                  Port 8000: FastAPI backend with hot-reload
                  Port 5173: Vite development server with reverse-proxy
```

---

### 2. Startup Step-by-Step Sequence

1. **Environment Configuration Ingestion:**
   Reads `.env` via Pydantic Settings, assigning type-safe defaults for host, port, target engine (`AUSTRO_E4P_AE330`), and database paths.
2. **Pre-Flight Automated Audit:**
   Executes `scripts/validate_environment.py`. If any check fails, execution immediately halts with exit code 1.
3. **Database Lifespan Mount:**
   FastAPI lifespan event connects to `data/spectar.db`, applies `PRAGMA journal_mode=WAL;`, runs schema migrations (`INIT_STATEMENTS`), and seeds initial engine specifications if the table is empty.
4. **Model Deserialization & Cache Initialization:**
   Inference engines initialize memory buffers for the 10 scikit-learn and neural models.
5. **Telemetry Streamer Initialization:**
   Circular ring buffer allocates 3,600 slots for sliding window analytics.
6. **Unified Static Asset Binding:**
   The production frontend bundle (`frontend/dist/`) is mounted at `/`, allowing operators to access the complete GCS GUI at `http://127.0.0.1:8000/` without running a separate Node.js server.

---

### 3. Graceful Shutdown & Signal Handling

When the operator issues a termination signal (`SIGINT` via Ctrl+C, or `SIGTERM` from Docker/Kubernetes):
1. **Signal Interception:** FastAPI lifespan and uvicorn capture the signal.
2. **Telemetry Drain:** Active WebSocket subscriptions are sent clean close frames (`1000 Normal Closure`).
3. **In-Flight Requests:** Active HTTP requests are allowed up to 5.0 seconds to finish.
4. **Database Flush:** SQLite executes `PRAGMA wal_checkpoint(TRUNCATE);`, committing pending write transactions to disk.
5. **Process Exit:** Process exits cleanly with status code 0.

---

### 4. Health & Liveness Endpoints

The platform provides standardized health inspection routes:

- **Root Liveness Probe:** `GET /health`
- **Namespaced Health Probe:** `GET /api/v1/health`

#### Example Health Response Payload:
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

If the operational database or twin state encounters an unrecoverable failure, the endpoint returns HTTP `503 Service Unavailable` with `status: "degraded"`, alerting upstream load balancers or orchestrators.
