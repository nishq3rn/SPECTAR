"""
PROJECT SPECTAR - Test State History & Persistence Repositories
Verifies persistent storage of twin state snapshots, telemetry observations, and diagnostic events.
"""

import pytest
import tempfile
import os
from telemetry.storage.state_history_repository import StateHistoryRepository
from telemetry.storage.telemetry_repository import TelemetryRepository
from telemetry.storage.event_repository import EventRepository
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.events.event_schema import TelemetryEvent, EventType, EventSeverity


@pytest.fixture
def temp_db():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield path
    if os.path.exists(path):
        os.remove(path)


def test_twin_state_snapshot_persistence(temp_db):
    repo = StateHistoryRepository(db_path=temp_db)

    snap_id = repo.save_snapshot(
        engine_id="AE330_TEST_99",
        state_version=1,
        timestamp=100.5,
        source_mode="simulated",
        state_dict={"engine_speed_rpm": 2100.0, "oil_pressure_bar": 4.5},
        residuals={"engine_speed_rpm": 5.0},
        z_scores={"engine_speed_rpm": 0.25},
        health_index=98.5,
        diagnostic_advisory="Nominal",
        validity_status="NOMINAL",
        is_valid=True,
    )
    assert snap_id.startswith("SNAP_")

    latest = repo.get_latest_snapshot("AE330_TEST_99")
    assert latest is not None
    assert latest["state_version"] == 1
    assert latest["health_index"] == 98.5
    assert latest["state"]["engine_speed_rpm"] == 2100.0

    recent = repo.get_recent_snapshots(limit=10, engine_id="AE330_TEST_99")
    assert len(recent) == 1
    assert recent[0]["snapshot_id"] == snap_id


def test_telemetry_observation_persistence(temp_db):
    repo = TelemetryRepository(db_path=temp_db)

    msg = TelemetryMessage(
        message_id="OBS_001",
        source_id="CAN_PORT",
        source_mode="live",
        timestamp=123.456,
        engine_id="AE330_TEST_99",
        payload={"engine_speed_rpm": 2150.0},
    )

    repo.save_message(msg)
    recent = repo.get_recent_observations(limit=10, engine_id="AE330_TEST_99")
    assert len(recent) == 1
    assert recent[0]["message_id"] == "OBS_001"
    assert recent[0]["canonical_payload"]["engine_speed_rpm"] == 2150.0


def test_telemetry_event_persistence(temp_db):
    repo = EventRepository(db_path=temp_db)

    event = TelemetryEvent(
        event_id="EVT_001",
        event_type=EventType.TELEMETRY_INGESTED.value,
        severity=EventSeverity.INFO.value,
        timestamp=100.0,
        source_mode="recorded",
        subsystem="INGESTION",
        message="Observation ingested successfully.",
        engine_id="AE330_TEST_99",
    )

    repo.save_event(event)
    events = repo.get_recent_events(limit=10)
    assert len(events) == 1
    assert events[0]["event_id"] == "EVT_001"
    assert events[0]["subsystem"] == "INGESTION"
