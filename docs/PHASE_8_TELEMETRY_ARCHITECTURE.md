# PROJECT SPECTAR — SPEC-DOC-100
## End-to-End Real-Time Telemetry Pipeline Architecture Specification
**Document ID:** SPEC-DOC-100  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Systems Architecture & Signal Processing Specification  
**Author:** Senior Real-Time Systems Architect & Integration Specialist

---

### 1. Architectural Overview & Design Principles

The Project SPECTAR real-time telemetry pipeline connects physical and simulated data sources to the digital twin and machine learning subsystems. The pipeline is designed around five core architectural principles:

1. **Modal Transparency & Provenance:** Every observation explicitly tags its operational origin (`recorded`, `simulated`, or `live`). Source identity is never stripped, obscured, or converted.
2. **First-Principles Plausibility:** Telemetry is audited against mathematical non-negativity and physical plausibility boundaries before entering the state updater.
3. **Multi-Rate Temporal Alignment:** Sensors reporting at disparate rates ($1\,\text{Hz}$ to $20\,\text{Hz}$) are aligned into synchronized temporal state frames without fabricating synthetic sensor points.
4. **Decoupled Asynchronous Processing:** Ingestion, validation, twin updating, and AI inference execute through bounded non-blocking queues, preventing consumer stalls from backing up network transports.
5. **Fail-Safe State Immutability:** Corrupted, stale, or out-of-order packets trigger diagnostic events and are archived historically without corrupting the active digital twin state vector.

---

### 2. End-to-End Pipeline Flow

```
                      +------------------------------------------+
                      |            TELEMETRY SOURCES             |
                      | Mode A: Recorded Replay (Historical Log) |
                      | Mode B: Controlled Physics Simulation    |
                      | Mode C: Live Ingestion Gateway (Future)  |
                      +------------------------------------------+
                                           |
                                           v
                      +------------------------------------------+
                      |          SOURCE ADAPTER LAYER            |
                      | - Normalizes protocol / file containers  |
                      | - Attaches source_mode & provenance      |
                      +------------------------------------------+
                                           |
                                           v
                      +------------------------------------------+
                      |         INGESTION & PARSING ENGINE       |
                      | 1. MessageParser: Unpacks JSON/Dict      |
                      | 2. SchemaValidator: Verifies schema v1.0 |
                      | 3. UnitValidator: Converts to base units |
                      | 4. SensorMapper: Maps aliases to canon   |
                      +------------------------------------------+
                                           |
                                           v
                      +------------------------------------------+
                      |      SYNCHRONISATION & QUALITY AUDIT     |
                      | 1. TimestampManager: Monotonic UTC clock |
                      | 2. DuplicateDetector: Ring-buffer filter |
                      | 3. StreamValidator: NaN/Inf/Rate-of-Chg  |
                      | 4. MultiRateAligner: Time-aligned packet |
                      +------------------------------------------+
                                           |
                                           v
                      +------------------------------------------+
                      |     BOUNDED QUEUE & STREAM PROCESSOR     |
                      | Capacity: 10,000 frames | Backpressure   |
                      +------------------------------------------+
                                   |                     |
                                   v                     v
            +------------------------------+  +------------------------------+
            |      TELEMETRY STORAGE       |  |      EVENT DISPATCHER        |
            | - Raw observations           |  | - Data quality warnings      |
            | - Normalised observations    |  | - Out-of-order notifications |
            | - Persistent SQLite tables   |  | - Sensor dropout alerts      |
            +------------------------------+  +------------------------------+
                                   |
                                   v
            +------------------------------------------------------------+
            |            DIGITAL TWIN INTEGRATION SERVICE                |
            | 1. MeasurementUpdater: Selects candidate channels          |
            | 2. DigitalTwinCore: Advances physical state observer       |
            | 3. ResidualEngine: Calculates r_i(t) and Z-scores          |
            | 4. HealthIndexer: Updates engine health index H_eng        |
            | 5. StateSnapshotRepository: Persists twin state version    |
            +------------------------------------------------------------+
                                   |
                                   v
            +------------------------------------------------------------+
            |               AI INFERENCE DISPATCHER                      |
            | - Checks feature window readiness                          |
            | - Dispatches to PredictionService (Anomaly / Classifiers)  |
            | - Validates prediction confidence and latency              |
            +------------------------------------------------------------+
                                   |
                                   v
            +------------------------------------------------------------+
            |               FASTAPI WEBSOCKET & REST API                 |
            | - Broadcasts live twin state and diagnostic advisories     |
            | - Serves historical trajectory and replay controls         |
            +------------------------------------------------------------+
```

---

### 3. Subsystem Breakdown

#### 3.1 Source Adapters (`telemetry/sources/`)
- **`RecordedReplayAdapter`:** Reads verified CSV/Parquet recordings, preserves original timestamps, supports variable playback speed ($0.1\times$ to $10.0\times$), pause, resume, and deterministic seeking.
- **`SimulationAdapter`:** Drives the Phase 7 `SimulationRunner`, streaming simulated telemetry with exact physics-based dynamics under controlled throttle and atmospheric scenarios.
- **`LiveSourceInterface`:** Implements the network transport protocol interface for future physical telemetry hardware or radio-link gateways, with explicit mock/disconnected validation.

#### 3.2 Ingestion & Normalization (`telemetry/ingestion/`)
- Validates the packet envelope against [configs/telemetry_schema.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/telemetry_schema.yaml).
- Translates channel aliases using the central [configs/sensor_registry.yaml](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/configs/sensor_registry.yaml).
- Converts all incoming units explicitly into standard SI / certified engineering units (e.g. $\text{psi} \to \text{bar}$, $^\circ\text{F} \to ^\circ\text{C}$, $\text{g/s} \to \text{L/h}$).

#### 3.3 Synchronisation & Quality (`telemetry/synchronisation/`, `telemetry/quality/`)
- Resolves timestamp discrepancies, detects duplicate frames using a memory-efficient SHA-256 hash ring buffer, rejects late out-of-order packets, and aligns multi-rate channels.
- Enforces strict data-quality rules: checks for NaNs, infinities, sensor freeze (stuck channels), rate-of-change spikes, and statutory limits.

#### 3.4 Bounded Streaming & Backpressure (`telemetry/streaming/`)
- Implements `BoundedMessageQueue` with a configurable capacity (default 10,000 frames).
- Provides three selectable backpressure policies: `DROP_OLDEST` (real-time priority), `BLOCK` (lossless replay priority), and `DROP_LATEST`.

#### 3.5 Digital Twin Integration (`telemetry/twin_integration/`)
- Interfaces directly with `DigitalTwinCore`.
- Distinguishes physical prediction steps from telemetry measurement updates.
- Increments state version numbers monotonically, calculates innovation residuals, and assesses validity states (`VALID_NOMINAL`, `WARNING_DEGRADED`, etc.).

#### 3.6 AI Inference Trigger (`telemetry/ai_integration/`)
- Maintains a real-time sliding feature buffer.
- Triggers `PredictionService` when required feature windows are satisfied without blocking the main telemetry processing loop.

---

### 4. Interfaces & Data Contracts

All internal components communicate via strongly-typed Python dataclasses:
- `TelemetryMessage`: Ingested packet envelope with header, payload, and provenance.
- `NormalisedObservation`: Standardized, validated, unit-converted channel observation.
- `TwinStateSnapshot`: Traceable snapshot of the engine state, residuals, and health index.
- `TelemetryEvent`: Structured audit, quality, or threshold violation event.
