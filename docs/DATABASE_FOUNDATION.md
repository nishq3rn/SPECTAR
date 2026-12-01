# Project SPECTAR — Database Architecture & Persistence Foundation
**Document ID:** `SPEC-DOC-015`  
**Phase:** `Phase 1: Repository Foundation & Core Architecture`  
**Classification:** Database Engineering Specification  
**Revision:** `1.0.0`

---

## 1. Architectural Strategy & Technology Decision

In compliance with **ADR-003** (Document `docs/TECHNOLOGY_DECISIONS.md`), Project **SPECTAR** employs an asynchronous **SQLite 3** persistence layer operating in **Write-Ahead Logging (WAL)** mode via the `aiosqlite` driver.

### Engineering Rationale:
1. **Zero External Daemon Dependency:** Eliminates runtime network failure modes between the FastAPI gateway and an external database container during initial local ground station development and flight replay testing.
2. **Deterministic Embedded ACID Transactions:** Guarantees full data integrity for metadata, dataset inventories, engine configuration baselines, and model registry records.
3. **High-Concurrency WAL Mode:** Write-Ahead Logging permits simultaneous concurrent readers without blocking writes, reducing read latency to under 1.5 milliseconds.
4. **Clean Abstraction for Phase 8 Transition:** The database access layer is encapsulated within `DatabaseManager`. In Phase 8, when high-frequency continuous telemetry streams require partitioned time-series storage, the persistence layer can transition cleanly to TimescaleDB / PostgreSQL without modifying business logic.

---

## 2. Pragmas & Connection Tuning

Every connection initialized by `DatabaseManager` automatically executes the following performance and integrity pragmas:

```sql
PRAGMA journal_mode = WAL;          -- Enables concurrent reads while writing
PRAGMA synchronous = NORMAL;        -- Balances durability with high-throughput I/O
PRAGMA foreign_keys = ON;           -- Enforces relational integrity across tables
PRAGMA busy_timeout = 5000;         -- 5-second backoff before throwing busy errors
PRAGMA cache_size = -64000;         -- Allocates 64 MB in-memory page cache
```

---

## 3. Relational Schema Architecture (DDL)

The database schema is initialized automatically in `./data/spectar.db` with the following 6 core tables:

### 3.1 `system_metadata`
Stores core application state, schema version, and environment markers.
```sql
CREATE TABLE IF NOT EXISTS system_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.2 `engine_configs`
Maintains certified engine specifications, FADEC parameters, and thermodynamic constants.
```sql
CREATE TABLE IF NOT EXISTS engine_configs (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    tcds_number TEXT NOT NULL,
    displacement_cc REAL NOT NULL,
    cylinders INTEGER NOT NULL,
    max_continuous_power_kw REAL NOT NULL,
    takeoff_power_kw REAL NOT NULL,
    max_rpm REAL NOT NULL,
    compression_ratio REAL NOT NULL,
    fuel_type TEXT NOT NULL,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.3 `datasets`
Catalog of all external and synthetic datasets ingested into SPECTAR.
```sql
CREATE TABLE IF NOT EXISTS datasets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    source TEXT NOT NULL,
    domain_tier TEXT NOT NULL,          -- TIER_1_REAL_AERO, TIER_2_BENCH, TIER_3_SYNTHETIC
    engine_type TEXT NOT NULL,
    file_path TEXT NOT NULL,
    format TEXT NOT NULL,               -- parquet, csv, mat
    records_count INTEGER DEFAULT 0,
    sampling_rate_hz REAL DEFAULT 1.0,
    is_synthetic INTEGER DEFAULT 0,
    verification_status TEXT DEFAULT 'unverified',
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.4 `telemetry_sessions`
Tracks simulated or live telemetry playback sessions and flight profiles.
```sql
CREATE TABLE IF NOT EXISTS telemetry_sessions (
    id TEXT PRIMARY KEY,
    session_name TEXT NOT NULL,
    source_type TEXT NOT NULL,          -- FILE_REPLAY, SYNTHETIC_STREAM, LIVE_HARDWARE
    target_engine_id TEXT NOT NULL,
    flight_phase TEXT DEFAULT 'LOITER',
    duration_seconds REAL DEFAULT 0.0,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ended_at TIMESTAMP,
    FOREIGN KEY(target_engine_id) REFERENCES engine_configs(id)
);
```

### 3.5 `model_registry`
Tracks all trained machine learning models, weights paths, metrics, and calibration status.
```sql
CREATE TABLE IF NOT EXISTS model_registry (
    id TEXT PRIMARY KEY,
    model_name TEXT NOT NULL,
    model_type TEXT NOT NULL,           -- ANOMALY_DETECTOR, FAULT_CLASSIFIER, RUL_ESTIMATOR
    target_subsystem TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    file_path TEXT NOT NULL,
    metrics_json TEXT,
    is_active INTEGER DEFAULT 0,
    trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 3.6 `audit_log`
Immutable operational event log for auditability and diagnostic tracking.
```sql
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    severity TEXT NOT NULL,             -- INFO, WARNING, ERROR, CRITICAL
    subsystem TEXT NOT NULL,
    details_json TEXT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 4. Connection Management & Health Probing

The `DatabaseManager` (`backend.app.database.connection`) provides:
1. **Async Context Management:** Clean asynchronous connection checkout via `aiosqlite.connect()`.
2. **Self-Healing Initialization:** Idempotent schema initialization checks if the database is uninitialized before first query execution.
3. **Deep Health Ping:** The `check_health()` method executes `SELECT 1;` and counts table registrations, measuring query latency in milliseconds and reporting status to `/health` and `/api/v1/health`.
4. **Graceful Shutdown:** Cleanly closes connection handles upon server shutdown.
