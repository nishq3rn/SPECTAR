# PROJECT SPECTAR — SPEC-DOC-102
## Telemetry Message Schema, Envelope Structure and Validation Rules
**Document ID:** SPEC-DOC-102  
**Phase:** 8 (Real-Time Telemetry Integration, Ingestion & Digital-Twin State Updating)  
**Status:** Approved / Active  
**Classification:** Telemetry Schema Definition & Envelope Specification  
**Author:** IoT Data-Pipeline Specialist & Backend Systems Engineer

---

### 1. Executive Summary

This document specifies the canonical telemetry message envelope for Project SPECTAR. Every telemetry frame arriving at the ingestion gateway—whether sourced from recorded flight files, physics simulations, or network streams—must conform to this schema.

The schema establishes:
- Standardized metadata headers for traceability and provenance.
- Strict rejection of missing mandatory fields, invalid modes, and non-numeric payloads.
- Prohibition of non-finite numbers (`NaN`, `+Inf`, `-Inf`) in payload channels.
- Support for optional declared engineering units enabling automated dimensional conversion.

---

### 2. Envelope Specification

The canonical telemetry message is represented in JSON format and implemented as the `TelemetryMessage` dataclass in [telemetry/ingestion/message_parser.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/message_parser.py).

```json
{
  "message_id": "REC_AE330_HIST_000042",
  "source_id": "HISTORICAL_REPLAY",
  "source_mode": "recorded",
  "engine_id": "AE330_UAV_001",
  "recording_id": "FLIGHT_LOG_2023_11_A",
  "sequence_number": 42,
  "timestamp": 1699988420.125,
  "ingestion_timestamp": 1699988420.130,
  "payload": {
    "engine_speed_rpm": 2150.0,
    "manifold_pressure_bar": 1.28,
    "oil_temperature_c": 86.5,
    "coolant_temperature_c": 82.0,
    "cylinder_head_temperature_c": 142.3,
    "exhaust_gas_temperature_c": 685.0,
    "oil_pressure_bar": 4.45,
    "fuel_flow_lph": 24.2,
    "throttle_pct": 74.5
  },
  "units": {
    "engine_speed_rpm": "rpm",
    "manifold_pressure_bar": "bar",
    "fuel_flow_lph": "lph"
  },
  "provenance_metadata": {
    "dataset_source": "data/processed/model_ready_telemetry.csv",
    "original_index": 42,
    "is_recorded": true
  }
}
```

---

### 3. Field Definitions and Types

| Field Name | Type | Mandatory | Description |
| :--- | :--- | :---: | :--- |
| `message_id` | String | Yes | Unique identifier for message tracking and deduplication. |
| `source_id` | String | Yes | Originating subsystem or network gateway name. |
| `source_mode` | String | Yes | Strict mode identifier: `"recorded"`, `"simulated"`, or `"live"`. |
| `engine_id` | String | Yes | Target aircraft propulsion unit serial or tail number. |
| `recording_id` | String | No | Identifier of the originating dataset, test run, or flight leg. |
| `sequence_number` | Integer | No | Monotonically increasing packet sequence counter. |
| `timestamp` | Float | Yes | Observation time expressed as seconds in UTC epoch or session elapsed seconds. |
| `ingestion_timestamp`| Float | Yes | Wall-clock UTC timestamp stamped upon arrival at ingestion gateway. |
| `payload` | Object | Yes | Key-value mapping of channel names to numerical measurement values. |
| `units` | Object | No | Key-value mapping of channel names to declared engineering unit strings. |
| `provenance_metadata`| Object | No | Key-value dictionary containing audit metadata, dataset source, or scenario parameters. |

---

### 4. Validation Rules & Rejection Criteria

The validator ([telemetry/ingestion/schema_validator.py](file:///Users/nishantprajapati/Documents/antigravity/aero%20piston%20fault%20prediction%20/telemetry/ingestion/schema_validator.py)) executes the following checks:

1. **Top-Level Structure:** The incoming payload must be a JSON dictionary. Strings or lists are rejected with HTTP 400.
2. **Mandatory Headers:** All four mandatory headers (`message_id`, `source_id`, `source_mode`, `timestamp`) must be present and non-null.
3. **Allowed Modes:** `source_mode` must be an exact match to `{"recorded", "simulated", "live"}`. Any other value is rejected.
4. **Positive Timestamp:** `timestamp` must be a positive numeric value ($t > 0$).
5. **Non-Empty Payload:** `payload` must be a dictionary with at least one measurement channel.
6. **No NaN or Infinite Values:** Any channel containing IEEE 754 `NaN`, `+Infinity`, or `-Infinity` triggers immediate frame rejection and emits a `TELEMETRY_REJECTED` event.
7. **Maximum Size Limit:** Payloads exceeding 50 channels or 100 KB raw byte size are rejected to safeguard memory.
