"""
PROJECT SPECTAR - Digital Twin Core & State Tracking Tests
Verifies twin initialization, stepping, telemetry observer mode, and residual generation.
"""

import pytest
from physics.digital_twin.twin_core import DigitalTwinCore
from physics.engine.engine_state import EngineState, EngineInputs


def test_twin_initialization_and_serialization():
    twin = DigitalTwinCore()
    state = twin.get_current_state()

    assert state.engine_speed_rpm == 890.0
    assert state.is_valid is True

    # Test serialization round-trip
    state_dict = state.to_dict()
    assert state_dict["engine_speed_rpm"] == 890.0
    reconstructed = EngineState.from_dict(state_dict)
    assert reconstructed.engine_speed_rpm == state.engine_speed_rpm
    assert reconstructed.manifold_pressure_bar == state.manifold_pressure_bar


def test_twin_step_simulation():
    twin = DigitalTwinCore()
    inputs = EngineInputs(throttle_pct=65.0, ambient_pressure_bar=1.01325, ambient_temperature_c=15.0)

    # Step simulation forward by 2.0 seconds (20 steps of 0.1s)
    for _ in range(20):
        out = twin.step_simulation(inputs, dt=0.1)

    assert out.timestamp_s == pytest.approx(2.0, abs=1e-3)
    assert out.state.engine_speed_rpm > 1500.0  # Spooled up from idle
    assert out.state.brake_power_kw > 20.0
    assert out.state.is_valid is True
    assert len(twin.state_history) == 21


def test_twin_update_from_telemetry():
    twin = DigitalTwinCore()

    # Ingest realistic telemetry frame
    packet = {
        "timestamp_s": 1.0,
        "throttle_pct": 50.0,
        "engine_speed_rpm": 2400.0,
        "manifold_pressure_bar": 1.65,
        "fuel_flow_lph": 18.0,
        "coolant_temperature_c": 86.0,
        "oil_temperature_c": 92.0,
        "cylinder_head_temperature_c": 140.0,
        "exhaust_gas_temperature_c": 640.0,
        "oil_pressure_bar": 4.10,
    }

    out = twin.update_from_telemetry(packet)

    assert out.timestamp_s == 1.0
    assert "manifold_pressure_bar" in out.residuals
    assert "oil_pressure_bar" in out.normalized_z_residuals
    assert 0.0 <= out.health_index <= 100.0
    assert isinstance(out.diagnostic_advisory, str)
