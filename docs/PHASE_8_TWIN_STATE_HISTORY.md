# PROJECT SPECTAR — SPEC-DOC-111
## Digital Twin State History, Snapshot Management and Versioning
**Document ID:** SPEC-DOC-111  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** State Persistence & Traceability Specification  
**Author:** Backend Systems Engineer & Digital Twin Architect

---

### 1. Executive Summary

A critical capability of the SPECTAR digital twin is continuous retrospective state reconstruction: the ability to rewind, inspect, and analyze any historical engine operating point during flight or post-mission debrief.

`SPEC-DOC-111` specifies the state history persistence mechanism, snapshot versioning, and trajectory replay interfaces implemented in [telemetry/storage/state_history_repository.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/storage/state_history_repository.py) and [telemetry/twin_integration/state_versioning.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/twin_integration/state_versioning.py).

---

### 2. State Snapshot Database Schema

Table `twin_state_snapshots` stores complete state representations and innovation residual vectors:

```sql
CREATE TABLE IF NOT EXISTS twin_state_snapshots (
    snapshot_id TEXT PRIMARY KEY,
    engine_id TEXT NOT NULL,
    state_version INTEGER NOT NULL,
    timestamp REAL NOT NULL,
    source_mode TEXT NOT NULL,
    state_vector_json TEXT NOT NULL,
    residuals_json TEXT NOT NULL,
    z_scores_json TEXT NOT NULL,
    health_index REAL NOT NULL,
    diagnostic_advisory TEXT,
    validity_status TEXT NOT NULL,
    is_valid BOOLEAN NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_twin_ts ON twin_state_snapshots(timestamp);
CREATE INDEX IF NOT EXISTS idx_twin_ver ON twin_state_snapshots(engine_id, state_version);
```

#### Fields Description
- `snapshot_id`: Unique identifier (e.g., `SNAP_A1B2C3D4E5F6`).
- `state_version`: Monotonically increasing 64-bit integer tracking every observer update.
- `state_vector_json`: Serialized continuous physical state vector ($N_{\text{rpm}}, P_{\text{map}}, T_{\text{cht}}, T_{\text{coolant}}, T_{\text{oil}}, \tau_{\text{brake}}, P_{\text{brake}}, \dot{m}_{\text{fuel}}, \eta_{\text{th}}$).
- `residuals_json` & `z_scores_json`: Un-normalized ($r_i$) and normalized ($z_i$) innovation residuals.
- `health_index`: Aggregate engine physical health score ($0.0 - 100.0$).
- `diagnostic_advisory`: Plain-text engineering advisory summarizing discrepancies.

---

### 3. Monotonic State Versioning

The `StateVersionTracker` enforces monotonic, lock-protected version numbering:
- Each engine instance begins at version 0.
- Every successful telemetry state update increments version by 1 ($v \leftarrow v + 1$).
- Failed updates (due to invalid data or stale timestamps) do not increment the version counter, ensuring unbroken sequential versioning without phantom gaps.

---

### 4. Trajectory Retrieval and Query Contracts

The repository exposes two primary access patterns:
1. **Latest State Point:** `get_latest_snapshot(engine_id)` returns the most recent state vector for dashboard gauges and telemetry cards.
2. **Sequential Trajectory Replay:** `get_trajectory(engine_id, start_version, limit)` streams ordered snapshots for historical trend plotting and AI model evaluation.
