"""
PROJECT SPECTAR - Numerical Integration and Time Manager Tests
Verifies ODE numerical stability, RK4 accuracy, sub-cycling, and telemetry clock monotonicity.
"""

import numpy as np
import pytest
from physics.numerical.integration import NumericalIntegrator, IntegratorType
from physics.numerical.time_manager import SimulationTimeManager


def test_rk4_analytical_exponential_decay():
    # dx/dt = -2.0 * x; analytical solution x(t) = x0 * exp(-2 * t)
    def decay_deriv(x, params):
        return -2.0 * x

    x0 = np.array([10.0])
    dt = 0.05

    # 1 step
    x_rk4 = NumericalIntegrator.step_rk4(decay_deriv, x0, {}, dt)
    analytical_x = 10.0 * np.exp(-2.0 * dt)

    # RK4 error should be less than 1e-6 for dt=0.05
    assert np.allclose(x_rk4, analytical_x, atol=1e-6)


def test_integration_subcycling():
    def decay_deriv(x, params):
        return -2.0 * x

    x0 = np.array([10.0])
    total_dt = 0.20  # Large step divided into sub-steps <= 0.05

    x_sub = NumericalIntegrator.step_with_subcycling(
        decay_deriv, x0, {}, total_dt, integrator_type=IntegratorType.RK4, max_substep=0.05
    )
    analytical_x = 10.0 * np.exp(-2.0 * total_dt)

    assert np.allclose(x_sub, analytical_x, atol=1e-5)


def test_simulation_time_manager_validation():
    tm = SimulationTimeManager(nominal_dt=0.05, max_allowable_step=0.50, min_allowable_step=0.001)

    # Step 1: initial timestamp
    dt1, status1 = tm.validate_and_advance(10.0)
    assert status1 == "INITIAL_STEP"

    # Step 2: normal forward step 50 ms
    dt2, status2 = tm.validate_and_advance(10.05)
    assert pytest.approx(dt2, abs=1e-4) == 0.05
    assert status2 == "NOMINAL_STEP"

    # Step 3: time reversal (packet out of order)
    dt3, status3 = tm.validate_and_advance(10.04)
    assert dt3 == 0.0
    assert status3 == "TIME_REVERSAL_IGNORED"

    # Step 4: large telemetry gap (2.0 seconds) -> clamped to max_allowable_step (0.50s)
    dt4, status4 = tm.validate_and_advance(12.05)
    assert pytest.approx(dt4, abs=1e-4) == 0.50
    assert status4 == "LARGE_TELEMETRY_GAP_CLAMPED"
