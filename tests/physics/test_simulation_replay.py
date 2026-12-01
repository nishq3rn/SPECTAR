"""
PROJECT SPECTAR - Simulation Runner & Mission Scenario Replay Tests
Verifies scenario generation, piecewise throttle profiles, and trajectory summaries.
"""

import pytest
from physics.digital_twin.simulation_runner import SimulationRunner


def test_ground_idle_scenario():
    runner = SimulationRunner()
    results = runner.run_scenario("ground_idle", duration_s=2.0, dt=0.1)

    assert len(results) == 20
    summary = runner.get_summary(results)

    assert summary["overall_validity"] is True
    assert pytest.approx(summary["engine_speed_rpm"]["final"], abs=50.0) == 890.0


def test_throttle_step_scenario():
    runner = SimulationRunner()
    # 10s run: steps from 0 to 50% at t=5s
    results = runner.run_scenario("throttle_step", duration_s=10.0, dt=0.1)

    assert len(results) == 100
    summary = runner.get_summary(results)

    # Initial speed should be idle, final speed should be higher due to 50% throttle
    assert results[0].state.engine_speed_rpm < results[-1].state.engine_speed_rpm
    assert summary["brake_power_kw"]["max"] > results[0].state.brake_power_kw


def test_custom_profile_runner():
    runner = SimulationRunner()
    times = [0.0, 2.0, 4.0]
    throttles = [0.0, 50.0, 20.0]

    results = runner.run_custom_profile(times, throttles, dt=0.1)
    assert len(results) == 40
    summary = runner.get_summary(results)
    assert summary["total_step_count"] == 40
