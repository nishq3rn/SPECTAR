"""
PROJECT SPECTAR - Physical Constraints and Safety Clamping Tests
Verifies mathematical non-negativity, plausibility envelopes, and EASA statutory limits.
"""

import pytest
from physics.engine.engine_parameters import EngineParameters
from physics.engine.engine_state import EngineState
from physics.constraints.physical_constraints import PhysicalConstraintChecker
from physics.constraints.parameter_validation import ParameterValidator


def test_nominal_state_constraint_pass():
    params = EngineParameters()
    checker = PhysicalConstraintChecker(params)

    # Clean ground idle state
    state = EngineState.create_ground_idle(0.0)
    is_valid, violations = checker.check_state_constraints(state)

    assert is_valid is True
    assert len(violations) == 0


def test_critical_and_warning_violations():
    params = EngineParameters()
    checker = PhysicalConstraintChecker(params)

    state = EngineState.create_ground_idle(0.0)
    # Inject EASA warning: CHT = 255 °C (limit 250 °C)
    state.cylinder_head_temperature_c = 255.0
    # Inject CRITICAL violation: Engine speed = 4600 RPM (plausibility limit 4500 RPM)
    state.engine_speed_rpm = 4600.0

    is_valid, violations = checker.check_state_constraints(state)

    assert is_valid is False
    severities = [v.severity for v in violations]
    assert "CRITICAL" in severities
    assert "WARNING" in severities


def test_apply_safety_clamps():
    params = EngineParameters()
    checker = PhysicalConstraintChecker(params)

    state = EngineState.create_ground_idle(0.0)
    state.engine_speed_rpm = 5500.0  # Runaway
    state.manifold_pressure_bar = -0.5 # Non-physical negative pressure
    state.fuel_flow_lph = -5.0 # Non-physical negative fuel

    clamped = checker.apply_safety_clamps(state)

    assert clamped.engine_speed_rpm == 4500.0
    assert clamped.manifold_pressure_bar == 0.10
    assert clamped.fuel_flow_lph == 0.0


def test_telemetry_packet_validation():
    valid_packet = {"engine_speed_rpm": 2400.0, "throttle_pct": 55.0}
    is_ok, missing = ParameterValidator.validate_telemetry_packet(valid_packet)
    assert is_ok is True
    assert len(missing) == 0

    invalid_packet = {"throttle_pct": 55.0}
    is_ok, missing = ParameterValidator.validate_telemetry_packet(invalid_packet)
    assert is_ok is False
    assert any("engine_speed_rpm" in err for err in missing)
