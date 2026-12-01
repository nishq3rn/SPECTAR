# PROJECT SPECTAR — SPEC-DOC-109
## Telemetry Storage Repository, Partitioning and Querying Specification
**Document ID:** SPEC-DOC-109  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Database Architecture & Storage Specification  
**Author:** Backend Systems Engineer & Data-Quality Specialist

---

### 1. Executive Summary

Telemetry storage in Project SPECTAR is designed to support high-throughput real-time ingestion, deterministic post-flight incident replay, and audit compliance. In accordance with the system integration mandate, the existing SQLite WAL database framework (`backend/app/database/`, `data/spectar.db`) is preserved and extended.

`SPEC-DOC-109` specifies the schema, indexing, transaction batching, and query interfaces implemented in [telemetry/storage/telemetry_repository.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/storage/telemetry_repository.py).

---

### 2. Telemetry Observations Schema

Table `telemetry_observations` stores both normalized engineering values and raw incoming datagrams to ensure zero loss of raw measurement context:

```sql
CREATE TABLE IF NOT EXISTS telemetry_observations (
    message_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    source_mode TEXT NOT NULL,
    engine_id TEXT NOT NULL,
    recording_id TEXT,
    sequence_number INTEGER,
    timestamp REAL NOT NULL,
    ingestion_timestamp REAL NOT NULL,
    canonical_payload_json TEXT NOT NULL,
    raw_payload_json TEXT NOT NULL,
    units_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_obs_ts ON telemetry_observations(timestamp);
CREATE INDEX IF NOT EXISTS idx_obs_engine ON telemetry_observations(engine_id, timestamp);
```

#### Field Explanations
- `message_id`: Primary key for deduplication and traceability.
- `source_mode`: Mandatory tag (`"recorded"`, `"simulated"`, or `"live"`).
- `timestamp`: Normalized observation time (UTC seconds).
- `ingestion_timestamp`: Physical arrival time at SPECTAR gateway.
- `canonical_payload_json`: Remapped, unit-converted channel values (JSON dictionary).
- `raw_payload_json`: Exact un-altered payload as received over network/file.
- `units_json`: Engineering unit mapping applied during normalization.

---

### 3. High-Throughput Write Batching

To avoid SQLite write-lock contention during high-frequency ingestion:
- Writes are grouped into transactions via `save_batch(messages)`.
- WAL (Write-Ahead Logging) mode is enforced:
  ```sql
  PRAGMA journal_mode=WAL;
  PRAGMA synchronous=NORMAL;
  ```
- Storage operations run in non-blocking try-except blocks within API handlers, ensuring that disk write latency never impedes the real-time telemetry processing stream.

---

### 4. Query Interfaces

The `TelemetryRepository` provides high-performance query methods:
- **`query_observations(engine_id, start_time, end_time, limit)`**: Retrieves sequential observations for incident reconstruction.
- **`get_recent_observations(limit, engine_id)`**: Retrieves recent observations in reverse chronological order for dashboard feeds.
