"""
PROJECT SPECTAR - Test Multi-Rate Sensor Channel Alignment
Verifies zero-order hold forwarding, expiration thresholds, and aligned frame construction.
"""

import pytest
from telemetry.synchronisation.multirate_aligner import MultiRateAligner, AlignedFrame


def test_multirate_forward_fill():
    aligner = MultiRateAligner()

    # Step 1: Ingest thermal sensor at t=1.0s (slow 1 Hz channel)
    f1 = aligner.align(
        timestamp=1.0,
        current_payload={"cylinder_head_temperature_c": 140.0, "engine_speed_rpm": 2100.0},
        required_channels=["engine_speed_rpm", "cylinder_head_temperature_c"],
    )
    assert f1.is_complete is True
    assert f1.channels["cylinder_head_temperature_c"] == 140.0
    assert "cylinder_head_temperature_c" not in f1.derived_channels

    # Step 2: Ingest dynamic RPM only at t=1.1s (10 Hz dynamic channel)
    f2 = aligner.align(
        timestamp=1.1,
        current_payload={"engine_speed_rpm": 2150.0},
        required_channels=["engine_speed_rpm", "cylinder_head_temperature_c"],
    )
    assert f2.is_complete is True
    assert f2.channels["engine_speed_rpm"] == 2150.0
    # CHT forward-filled
    assert f2.channels["cylinder_head_temperature_c"] == 140.0
    assert "cylinder_head_temperature_c" in f2.derived_channels


def test_hold_horizon_expiration():
    # Set tight hold horizon of 0.5s for test
    aligner = MultiRateAligner(hold_limits={"coolant_temperature_c": 0.5, "engine_speed_rpm": 0.2})

    aligner.align(
        timestamp=0.0,
        current_payload={"coolant_temperature_c": 80.0, "engine_speed_rpm": 2000.0},
        required_channels=["coolant_temperature_c", "engine_speed_rpm"],
    )

    # After 1.0s (> 0.5s limit), coolant temp should expire and be declared missing
    f_stale = aligner.align(
        timestamp=1.0,
        current_payload={"engine_speed_rpm": 2020.0},
        required_channels=["coolant_temperature_c", "engine_speed_rpm"],
    )
    assert f_stale.is_complete is False
    assert "coolant_temperature_c" in f_stale.missing_channels
    assert "coolant_temperature_c" not in f_stale.channels
