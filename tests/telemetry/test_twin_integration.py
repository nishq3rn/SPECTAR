"""
PROJECT SPECTAR - Test Digital Twin State Updating
Verifies that telemetry messages update Phase 7 DigitalTwinCore, advance state versions,
and compute innovation residuals and health indices without corruption.
"""

import pytest
from telemetry.twin_integration.twin_update_service import TwinUpdateService, TwinUpdateResult
from telemetry.ingestion.message_parser import TelemetryMessage
from physics.digital_twin.twin_core import DigitalTwinCore


def test_twin_state_update_nominal():
    service = TwinUpdateService()
    service.reset()

    msg = TelemetryMessage(
        message_id="TWIN_TEST_01",
        source_id="BENCH_01",
        source_mode="simulated",
        timestamp=0.10,
        engine_id="AE330_TEST_UAV",
        payload={
            "engine_speed_rpm": 2100.0,
            "manifold_pressure_bar": 1.25,
            "oil_temperature_c": 85.0,
            "coolant_temperature_c": 82.0,
            "oil_pressure_bar": 4.5,
            "fuel_flow_lph": 24.0,
            "throttle_pct": 75.0,
        },
    )

    result: TwinUpdateResult = service.update_from_message(msg)

    assert result.success is True
    assert result.state_version == 1
    assert result.outputs is not None
    assert result.health_index > 0.0
    assert result.outputs.state.engine_speed_rpm > 0.0


def test_twin_state_version_monotonicity():
    service = TwinUpdateService()
    service.reset()

    for i in range(1, 6):
        msg = TelemetryMessage(
            message_id=f"TWIN_SEQ_{i}",
            source_id="BENCH_01",
            source_mode="recorded",
            timestamp=0.10 * i,
            engine_id="AE330_TEST_UAV",
            payload={"engine_speed_rpm": 2100.0 + i, "manifold_pressure_bar": 1.25},
        )
        res = service.update_from_message(msg)
        assert res.success is True
        assert res.state_version == i


def test_stale_timestamp_rejection_protects_twin():
    service = TwinUpdateService()
    service.reset()

    # Step forward to t = 10.0s
    msg_fwd = TelemetryMessage(
        message_id="TWIN_FWD",
        source_id="BENCH_01",
        source_mode="live",
        timestamp=10.0,
        engine_id="AE330_TEST_UAV",
        payload={"engine_speed_rpm": 2100.0},
    )
    service.update_from_message(msg_fwd)

    # Attempt to inject older stale telemetry at t = 5.0s (< 10.0s)
    msg_stale = TelemetryMessage(
        message_id="TWIN_STALE",
        source_id="BENCH_01",
        source_mode="live",
        timestamp=5.0,
        engine_id="AE330_TEST_UAV",
        payload={"engine_speed_rpm": 1800.0},
    )
    res_stale = service.update_from_message(msg_stale)

    # Stale observation must be rejected to prevent state corruption
    assert res_stale.success is False
    assert "stale" in res_stale.error_message.lower()
