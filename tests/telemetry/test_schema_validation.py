"""
PROJECT SPECTAR - Test Telemetry Schema Validation
Verifies mandatory envelope headers, allowed source modes, payload formats, and rejection criteria.
"""

import pytest
import numpy as np
from telemetry.ingestion.schema_validator import TelemetrySchemaValidator


@pytest.fixture
def validator():
    return TelemetrySchemaValidator()


def test_valid_message_schema(validator):
    msg = {
        "message_id": "MSG_001",
        "source_id": "DAQ_01",
        "source_mode": "recorded",
        "timestamp": 1690000000.5,
        "payload": {"engine_speed_rpm": 2100.0, "oil_pressure_bar": 4.5},
    }
    is_valid, errors = validator.validate_message(msg)
    assert is_valid is True
    assert len(errors) == 0


def test_missing_mandatory_headers(validator):
    # Missing source_mode and timestamp
    msg = {
        "message_id": "MSG_002",
        "source_id": "DAQ_01",
        "payload": {"engine_speed_rpm": 2100.0},
    }
    is_valid, errors = validator.validate_message(msg)
    assert is_valid is False
    assert any("source_mode" in err for err in errors)
    assert any("timestamp" in err for err in errors)


def test_invalid_source_mode(validator):
    msg = {
        "message_id": "MSG_003",
        "source_id": "DAQ_01",
        "source_mode": "experimental_unsupported",
        "timestamp": 100.0,
        "payload": {"rpm": 2000.0},
    }
    is_valid, errors = validator.validate_message(msg)
    assert is_valid is False
    assert any("Invalid source_mode" in err for err in errors)


def test_empty_or_non_dict_payload(validator):
    msg_empty = {
        "message_id": "MSG_004",
        "source_id": "DAQ_01",
        "source_mode": "live",
        "timestamp": 100.0,
        "payload": {},
    }
    is_valid, errors = validator.validate_message(msg_empty)
    assert is_valid is False
    assert any("empty" in err for err in errors)

    msg_non_dict = {
        "message_id": "MSG_005",
        "source_id": "DAQ_01",
        "source_mode": "live",
        "timestamp": 100.0,
        "payload": [2100.0, 4.5],
    }
    is_valid, errors = validator.validate_message(msg_non_dict)
    assert is_valid is False
    assert any("dictionary" in err for err in errors)


def test_nan_or_inf_in_payload(validator):
    msg_nan = {
        "message_id": "MSG_006",
        "source_id": "DAQ_01",
        "source_mode": "simulated",
        "timestamp": 100.0,
        "payload": {"engine_speed_rpm": float("nan")},
    }
    is_valid, errors = validator.validate_message(msg_nan)
    assert is_valid is False
    assert any("NaN" in err for err in errors)

    msg_inf = {
        "message_id": "MSG_007",
        "source_id": "DAQ_01",
        "source_mode": "simulated",
        "timestamp": 100.0,
        "payload": {"manifold_pressure_bar": float("inf")},
    }
    is_valid, errors = validator.validate_message(msg_inf)
    assert is_valid is False
    assert any("Infinite" in err for err in errors)
