# PROJECT SPECTAR — SPEC-DOC-104
## Telemetry Ingestion Pipeline and Gateway Architecture
**Document ID:** SPEC-DOC-104  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Systems Integration & Pipeline Specification  
**Author:** Real-Time Systems Architect & Backend Systems Engineer

---

### 1. Executive Summary

The Project SPECTAR Telemetry Ingestion Pipeline serves as the authoritative gateway for all engine sensor measurements. It transforms disparate, asynchronously delivered datagrams into strictly structured, normalized, and dimensionally sound observations ready for digital-twin state updating and AI inference.

The pipeline architecture enforces:
- **Loose Coupling:** Gateway ingestion is decoupled from digital-twin physics execution via bounded in-memory queues.
- **Fail-Safe Validation:** Faulty or malicious frames are filtered before reaching the physics core.
- **Traceability:** Full provenance—from raw network bytes to normalized physical variables—is stamped onto every packet.

---

### 2. End-to-End Pipeline Workflow

```mermaid
flowchart TD
    A["Raw Telemetry Input (JSON / REST / Socket / Replay)"] --> B["Step 1: Message Parser (Unpack & Envelope)"]
    B --> C["Step 2: Schema Validator (Headers, Modes, Types)"]
    C -- "Validation Failed" --> D["Emit TELEMETRY_REJECTED Event & Return 400"]
    C -- "Validation Passed" --> E["Step 3: Sensor Mapper (Alias Remapping)"]
    E --> F["Step 4: Unit Validator (SI Standardisation)"]
    F --> G["Step 5: Multi-Rate Aligner & Quality Audit"]
    G --> H["Step 6: Enqueue into BoundedMessageQueue"]
    H --> I["Step 7: Async Worker Dispatch to DigitalTwinCore"]
    H --> J["Step 8: Async Persistence to SQLite (WAL)"]
```

---

### 3. Pipeline Processing Stages

#### 3.1 Stage 1: Message Parsing & Envelope Construction
- **Component:** [telemetry/ingestion/message_parser.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/message_parser.py)
- Accepts string, bytes, or dictionary inputs.
- Parses JSON content and generates a `TelemetryMessage` instance.
- Stamps `ingestion_timestamp = time.time()` to preserve network arrival latency.

#### 3.2 Stage 2: Schema & Mode Validation
- **Component:** [telemetry/ingestion/schema_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/schema_validator.py)
- Confirms presence of mandatory headers (`message_id`, `source_id`, `source_mode`, `timestamp`).
- Validates that `source_mode` is strictly one of `{"recorded", "simulated", "live"}`.
- Audits numerical values to reject `NaN` and `Infinity`.

#### 3.3 Stage 3: Sensor Alias Resolution
- **Component:** [telemetry/ingestion/sensor_mapper.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/sensor_mapper.py)
- Resolves known telemetry aliases (e.g., `crank_rpm` $\rightarrow$ `engine_speed_rpm`).
- Preserves unrecognized channels without truncation.

#### 3.4 Stage 4: Dimensional Unit Normalization
- **Component:** [telemetry/ingestion/unit_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/unit_validator.py)
- Converts non-SI or aviation units into canonical standards (PSI $\rightarrow$ bar, °F $\rightarrow$ °C, GPH $\rightarrow$ L/h, knots $\rightarrow$ m/s).
- Logs applied conversion strings into message provenance metadata.

#### 3.5 Stage 5: Streaming Queue Handoff
- **Component:** [telemetry/streaming/message_queue.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/streaming/message_queue.py)
- Pushes normalized observation into thread-safe FIFO queue under configured backpressure policies.

---

### 4. Ingestion Results and Metrics

Every ingestion attempt yields an `IngestionResult` dataclass containing:
- `success`: Boolean status flag.
- `message_id`: Extracted or assigned message identifier.
- `canonical_payload`: Fully remapped and unit-normalized channel values.
- `units_applied`: Canonical units associated with each channel.
- `conversions_applied`: List of dimensional transforms performed.
- `errors` / `warnings`: Detailed validation messages.
- `normalized_message`: Ready-to-process `TelemetryMessage` object.
