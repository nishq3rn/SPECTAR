# PROJECT SPECTAR — SPEC-DOC-119
## End-to-End Telemetry Integration Demonstration and Verification Playbook
**Document ID:** SPEC-DOC-119  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Verification Playbook & Integration Demonstration  
**Author:** Experimental Validation Engineer & Systems Integration Specialist

---

### 1. Executive Summary

`SPEC-DOC-119` establishes the formal verification playbook demonstrating end-to-end telemetry acquisition, schema validation, sensor mapping, digital-twin state updating, and AI inference dispatch in Project SPECTAR.

---

### 2. Demonstration Workflows

#### Demonstration A: Recorded Historical Dataset Replay
1. **Initialize Replay Session:**
   ```bash
   curl -X POST http://localhost:8000/api/v1/replay/start \
     -H "Content-Type: application/json" \
     -d '{"dataset_path": "data/processed/model_ready_telemetry.csv", "speed_multiplier": 2.0}'
   ```
2. **Execute Single Step:**
   ```bash
   curl -X POST http://localhost:8000/api/v1/replay/step
   ```
3. **Verify State Propagation:**
   `GET /api/v1/telemetry/latest` reflects updated state version, calculated residuals, and current physical health index.

---

#### Demonstration B: Physics-Based Simulation Ingestion (Mode B)
1. Generate multi-physics scenario messages using `SimulationAdapter` ([telemetry/sources/simulation_adapter.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/sources/simulation_adapter.py)):
   ```python
   adapter = SimulationAdapter()
   messages = adapter.generate_scenario_messages(scenario_name="takeoff_climb", duration_s=10.0)
   ```
2. Feed batch through `IngestionService` and `TwinUpdateService`.
3. Confirm that all messages carry `source_mode="simulated"` and that digital-twin state transitions track dynamic takeoff manifold pressure ($1.80\,\text{bar}$) and engine speed ($2300\,\text{RPM}$).

---

#### Demonstration C: Live Network Telemetry Ingestion (Mode C)
1. Transmit JSON packet over HTTP:
   ```bash
   curl -X POST http://localhost:8000/api/v1/telemetry/ingest \
     -H "Content-Type: application/json" \
     -d '{
       "message_id": "DEMO_LIVE_001",
       "source_id": "AVIONICS_GATEWAY",
       "source_mode": "live",
       "timestamp": 1700000001.0,
       "engine_id": "AE330_UAV_001",
       "payload": {
         "engine_speed_rpm": 2180.0,
         "manifold_pressure_bar": 1.26,
         "oil_pressure_bar": 4.6
       }
     }'
   ```
2. Inspect response: confirms `status="success"`, `twin_updated=true`, `health_index=98.5`.
3. Query `GET /api/v1/telemetry/status`: verifies `hardware_verified: false` flag and gateway packet count increment.

---

### 3. Automated Verification Matrix

The end-to-end integration is validated through 45 automated test cases in `tests/telemetry/`:
- `test_ingestion.py`: Ingestion pipeline parsing and normalization.
- `test_schema_validation.py`: Envelope rules, NaN/Inf rejection, mode validation.
- `test_unit_validation.py`: SI and dimensional conversions.
- `test_timestamp_handling.py`: Monotonicity and reversal detection.
- `test_multirate_alignment.py`: ZOH hold horizons and frame construction.
- `test_duplicate_detection.py`: Retransmission suppression.
- `test_stream_quality.py`: Range checks, rate-of-change, and sensor freeze.
- `test_queue_management.py`: Capacity limits and backpressure policies.
- `test_twin_integration.py`: Digital twin updates, state versioning, residuals.
- `test_ai_integration.py`: Feature buffers, model dispatch, and prediction contracts.
- `test_state_history.py`: SQLite snapshot persistence and query retrieval.
- `test_failure_recovery.py`: Corrupt frame handling, jitter resolution, and recovery.
