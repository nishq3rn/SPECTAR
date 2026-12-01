"""
PROJECT SPECTAR - Rotational Dynamics & Torque Model Tests
Verifies shaft dynamics, propeller load torque, and Millington-Hartles friction losses.
"""

import math
import pytest
from physics.engine.engine_parameters import EngineParameters
from physics.dynamics.rotational_dynamics import RotationalDynamicsModel
from physics.dynamics.torque_model import TorqueModel
from physics.dynamics.power_model import PowerModel
from physics.dynamics.mechanical_losses import MechanicalLossesModel


def test_rotational_dynamics_conversions():
    params = EngineParameters()
    model = RotationalDynamicsModel(params)

    # 3880 RPM conversion to rad/s
    omega = model.rpm_to_rad_s(3880.0)
    assert pytest.approx(omega, rel=1e-3) == (2.0 * math.pi * 3880.0) / 60.0

    # Back to RPM
    rpm = model.rad_s_to_rpm(omega)
    assert pytest.approx(rpm, rel=1e-4) == 3880.0


def test_propeller_load_torque():
    params = EngineParameters()
    model = RotationalDynamicsModel(params)

    # Idle load is low (< 100 Nm)
    t_idle = model.calculate_propeller_load_torque(890.0)
    assert 10.0 < t_idle < 60.0

    # Rated takeoff speed load matches engine full torque capability (~300 - 360 Nm)
    t_takeoff = model.calculate_propeller_load_torque(3880.0)
    assert 280.0 < t_takeoff < 380.0


def test_angular_acceleration_equilibrium():
    params = EngineParameters()
    model = RotationalDynamicsModel(params)

    # Balanced torque: alpha = 0
    alpha_eq = model.calculate_angular_acceleration(t_indicated_nm=350.0, t_friction_nm=50.0, t_load_nm=300.0)
    assert pytest.approx(alpha_eq, abs=1e-5) == 0.0

    # Acceleration: T_ind > T_fric + T_load
    alpha_acc = model.calculate_angular_acceleration(t_indicated_nm=400.0, t_friction_nm=50.0, t_load_nm=300.0)
    expected_alpha = 50.0 / params.effective_inertia_kg_m2
    assert pytest.approx(alpha_acc, rel=1e-3) == expected_alpha


def test_mechanical_losses_cold_oil_penalty():
    params = EngineParameters()
    losses = MechanicalLossesModel(params)

    # Losses at 90 °C oil (warmed up)
    t_warm, fmep_warm, pmep_warm = losses.calculate_losses(rpm=2500.0, p_max_bar=120.0, map_bar=1.8, oil_temp_c=90.0)

    # Losses at 15 °C oil (cold engine start)
    t_cold, fmep_cold, pmep_cold = losses.calculate_losses(rpm=2500.0, p_max_bar=120.0, map_bar=1.8, oil_temp_c=15.0)

    # Cold friction torque must be significantly higher due to oil viscosity
    assert t_cold > t_warm
    assert fmep_cold > fmep_warm


def test_torque_and_power_limits():
    params = EngineParameters()
    t_model = TorqueModel(params)
    p_model = PowerModel()

    # Indicated torque at takeoff fuel flow (m_dot_f ~ 0.009 kg/s)
    t_ind, imep, p_max = t_model.calculate_indicated_torque(m_dot_fuel_kg_s=0.009, rpm=3880.0, map_bar=3.10)
    assert 350.0 < t_ind < 480.0
    assert 120.0 < p_max < 185.0

    # Brake power calculation
    p_w, p_kw = p_model.calculate_power(torque_nm=325.0, rpm=3880.0)
    assert pytest.approx(p_kw, rel=1e-2) == 132.0  # Certified Austro AE330 132 kW rating
