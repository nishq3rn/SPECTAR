"""
PROJECT SPECTAR - Test Failure Recovery & Resiliency
Verifies graceful handling of corrupt packets, network out-of-order jitter, and twin state integrity preservation.
"""

import pytest
from telemetry.ingestion.ingestion_service import IngestionService
from telemetry.synchronisation.ordering import PacketReorderBuffer
from telemetry.twin_integration.twin_update_service import TwinUpdateService
from telemetry.ingestion.message_parser import TelemetryMessage


def test_corrupt_payload_graceful_rejection():
    service = IngestionService()

    # Empty payload
    res_empty = service.ingest({"message_id": "M1", "source_mode": "live", "timestamp": 10.0, "payload": {}})
    assert res_empty.success is False

    # NaN channel value
    res_nan = service.ingest({
        "message_id": "M2",
        "source_mode": "live",
        "timestamp": 10.0,
        "payload": {"engine_speed_rpm": float("nan")},
    })
    assert res_nan.success is False


def test_packet_reorder_buffer_jitter_resolution():
    buf = PacketReorderBuffer(buffer_capacity=10, max_lateness_s=1.0)

    # Ingest out of order: t=2.0, t=1.0, t=3.0
    m2 = TelemetryMessage(message_id="M2", source_id="NET", source_mode="live", timestamp=2.0, payload={"x": 2})
    m1 = TelemetryMessage(message_id="M1", source_id="NET", source_mode="live", timestamp=1.0, payload={"x": 1})
    m3 = TelemetryMessage(message_id="M3", source_id="NET", source_mode="live", timestamp=3.0, payload={"x": 3})

    assert buf.push(m2) is None
    assert buf.push(m1) is None
    assert buf.push(m3) is None

    ordered = buf.flush()
    assert len(ordered) == 3
    assert ordered[0].timestamp == 1.0
    assert ordered[1].timestamp == 2.0
    assert ordered[2].timestamp == 3.0


def test_twin_state_preservation_on_invalid_data():
    service = TwinUpdateService()
    service.reset()

    # Step 1: Nominal update
    m_nominal = TelemetryMessage(
        message_id="NOM_01",
        source_id="BENCH",
        source_mode="simulated",
        timestamp=1.0,
        payload={"engine_speed_rpm": 2100.0, "manifold_pressure_bar": 1.25},
    )
    res_nom = service.update_from_message(m_nominal)
    assert res_nom.success is True
    initial_ver = res_nom.state_version

    # Step 2: Corrupted or stale packet arrives (older timestamp)
    m_corrupt = TelemetryMessage(
        message_id="STALE_01",
        source_id="BENCH",
        source_mode="simulated",
        timestamp=0.5,  # Stale timestamp
        payload={"engine_speed_rpm": 9999.0},
    )
    res_corrupt = service.update_from_message(m_corrupt)
    assert res_corrupt.success is False

    # Twin state was NOT corrupted and version remains at initial_ver
    current_state = service.get_latest_state()
    assert current_state.engine_speed_rpm > 0.0
    assert service.state_tracker.get_current_version(m_corrupt.engine_id) == initial_ver
