"""
PROJECT SPECTAR - Test Telemetry Duplicate Detector
Verifies identification and suppression of retransmitted packets via ID, sequence, and payload hashing.
"""

import pytest
from telemetry.synchronisation.duplicate_detector import DuplicateDetector
from telemetry.ingestion.message_parser import TelemetryMessage


def test_unique_message_id_duplicate_detection():
    detector = DuplicateDetector(history_capacity=100)

    msg1 = TelemetryMessage(
        message_id="NET_PKT_99812",
        source_id="LIVE_GATEWAY",
        source_mode="live",
        timestamp=100.0,
        payload={"engine_speed_rpm": 2100.0},
    )

    # First arrival: unique
    assert detector.is_duplicate(msg1) is False

    # Second arrival with exact same message_id: duplicate
    assert detector.is_duplicate(msg1) is True


def test_sequence_number_duplicate_detection():
    detector = DuplicateDetector(history_capacity=100)

    msg1 = TelemetryMessage(
        message_id="MSG_001",
        source_id="CAN_BUS_01",
        source_mode="recorded",
        timestamp=100.0,
        sequence_number=42,
        payload={"engine_speed_rpm": 2100.0},
    )
    msg2 = TelemetryMessage(
        message_id="MSG_002",
        source_id="CAN_BUS_01",
        source_mode="recorded",
        timestamp=100.1,
        sequence_number=42,  # Duplicate sequence number from same source
        payload={"engine_speed_rpm": 2105.0},
    )

    assert detector.is_duplicate(msg1) is False
    assert detector.is_duplicate(msg2) is True


def test_content_hash_duplicate_detection():
    detector = DuplicateDetector(history_capacity=100)

    msg1 = TelemetryMessage(
        message_id="MSG_AUTO_001",
        source_id="GENERIC_SRC",
        source_mode="simulated",
        timestamp=50.0,
        sequence_number=None,
        payload={"engine_speed_rpm": 2100.0, "oil_pressure_bar": 4.5},
    )
    msg_dup = TelemetryMessage(
        message_id="MSG_AUTO_002",
        source_id="GENERIC_SRC",
        source_mode="simulated",
        timestamp=50.0,
        sequence_number=None,
        payload={"engine_speed_rpm": 2100.0, "oil_pressure_bar": 4.5},
    )

    assert detector.is_duplicate(msg1) is False
    assert detector.is_duplicate(msg_dup) is True


def test_capacity_ring_buffer_eviction():
    detector = DuplicateDetector(history_capacity=2)

    m1 = TelemetryMessage(message_id="M_01", source_id="S", source_mode="live", timestamp=1.0, payload={"x": 1})
    m2 = TelemetryMessage(message_id="M_02", source_id="S", source_mode="live", timestamp=2.0, payload={"x": 2})
    m3 = TelemetryMessage(message_id="M_03", source_id="S", source_mode="live", timestamp=3.0, payload={"x": 3})

    detector.is_duplicate(m1)
    detector.is_duplicate(m2)
    detector.is_duplicate(m3)  # Evicts m1

    # m1 should now not be in cache
    assert detector.is_duplicate(m1) is False
