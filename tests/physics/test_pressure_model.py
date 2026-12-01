"""
PROJECT SPECTAR - Intake Manifold Pressure and Airflow Tests
Verifies manifold filling dynamics, speed-density breathing, and intercooler cooling.
"""

import pytest
from physics.engine.engine_parameters import EngineParameters
from physics.intake.pressure_model import ManifoldPressureModel
from physics.intake.airflow_model import AirflowModel
from physics.intake.intake_conditions import IntakeConditions


def test_intake_conditions_intercooler_cooling():
    # Ambient: 15 °C (288.15 K), 1.013 bar. Boost: 3.0 bar (PR ~ 3.0)
    t_im_k, t_im_c = IntakeConditions.calculate_intake_temperature(
        ambient_temp_k=288.15,
        ambient_pressure_bar=1.01325,
        manifold_pressure_bar=3.0,
    )

    # Compressor heats air, intercooler cools it significantly below 60 °C
    assert 25.0 < t_im_c < 60.0
    assert t_im_k > 288.15


def test_volumetric_efficiency_speed_density():
    params = EngineParameters()
    airflow = AirflowModel(params)

    # Volumetric efficiency around peak torque RPM (2400 RPM)
    eta_v = airflow.calculate_volumetric_efficiency(rpm=2400.0, manifold_pressure_bar=1.5)
    assert 0.85 < eta_v < 0.98

    # Mass airflow scales with manifold pressure (density)
    m_dot_low = airflow.calculate_cylinder_air_mass_flow(rpm=2500.0, manifold_pressure_bar=1.0, intake_temp_k=300.0)
    m_dot_high = airflow.calculate_cylinder_air_mass_flow(rpm=2500.0, manifold_pressure_bar=2.0, intake_temp_k=300.0)

    # Doubling pressure roughly doubles mass flow inducted
    assert pytest.approx(m_dot_high / m_dot_low, rel=0.15) == 2.0


def test_manifold_filling_derivative():
    params = EngineParameters()
    pressure_model = ManifoldPressureModel(params)

    # If compressor delivers more air than cylinder inducts: dMAP/dt > 0 (boost building)
    d_map_pos = pressure_model.calculate_manifold_pressure_derivative(
        current_map_bar=1.2,
        intake_temp_k=310.0,
        m_dot_comp=0.080,
        m_dot_cyl=0.040,
    )
    assert d_map_pos > 0.0

    # If cylinder breathes faster than compressor supplies: dMAP/dt < 0
    d_map_neg = pressure_model.calculate_manifold_pressure_derivative(
        current_map_bar=2.0,
        intake_temp_k=310.0,
        m_dot_comp=0.030,
        m_dot_cyl=0.070,
    )
    assert d_map_neg < 0.0
