"""
PROJECT SPECTAR - Test Telemetry Ingestion Service
Verifies parsing, schema validation, sensor mapping, and normalized message output.
"""

import pytest
import time
from telemetry.ingestion.ingestion_service import IngestionService, IngestionResult
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.events.event_manager import EventManager


def test_valid_telemetry_ingestion():
    service = IngestionService()
    payload = {
        "engine_speed_rpm": 2150.0,
        "manifold_pressure_bar": 1.25,
        "coolant_temp_c": 82.5,
        "oil_temp_c": 88.0,
        "oil_pressure_bar": 4.5,
        "fuel_flow_lph": 24.5,
    }
    raw_packet = {
        "message_id": "TEST_INGEST_001",
        "source_id": "TEST_BENCH",
        "source_mode": "recorded",
        "timestamp": 120.5,
        "engine_id": "AE330_TEST_01",
        "payload": payload,
    }

    result: IngestionResult = service.ingest(raw_packet)

    assert result.success is True
    assert result.message_id == "TEST_INGEST_001"
    assert result.source_mode == "recorded"
    assert result.timestamp == 120.5
    assert "engine_speed_rpm" in result.canonical_payload
    assert result.canonical_payload["engine_speed_rpm"] == 2150.0
    assert result.normalized_message is not None
    assert result.message.engine_id == "AE330_TEST_01"


def test_alias_resolution_during_ingestion():
    service = IngestionService()
    # Use aliases: rpm, map, egt, cht
    payload = {
        "rpm": 2200.0,
        "map": 1.30,
        "oil_temp": 90.0,
        "egt": 700.0,
    }
    raw_packet = {
        "message_id": "TEST_ALIAS_002",
        "source_id": "BENCH_ALIAS",
        "source_mode": "simulated",
        "timestamp": 125.0,
        "payload": payload,
    }

    result = service.ingest(raw_packet)
    assert result.success is True
    assert "engine_speed_rpm" in result.canonical_payload
    assert "manifold_pressure_bar" in result.canonical_payload
    assert "oil_temperature_c" in result.canonical_payload
    assert "exhaust_gas_temperature_c" in result.canonical_payload


def test_invalid_source_mode_rejection():
    service = IngestionService()
    raw_packet = {
        "message_id": "TEST_INVALID_MODE",
        "source_id": "UNKNOWN",
        "source_mode": "unsupported_virtual_mode",
        "timestamp": 10.0,
        "payload": {"engine_speed_rpm": 2000.0},
    }

    result = service.ingest(raw_packet)
    assert result.success is False
    assert len(result.errors) > 0
    assert any("source_mode" in err.lower() for err in result.errors)


def test_corrupted_json_string_ingestion():
    service = IngestionService()
    corrupt_str = "NOT_A_VALID_JSON_OBJECT_{{"

    result = service.ingest(corrupt_str)
    assert result.success is False
    assert "PARSE_FAILED" in result.message_id
    assert len(result.errors) > 0
