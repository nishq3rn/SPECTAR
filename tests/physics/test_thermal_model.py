"""
PROJECT SPECTAR - Thermal Model and Heat Balance Tests
Verifies 3-node thermal network, First Law energy closure, and oil pressure characteristics.
"""

import pytest
from physics.engine.engine_parameters import EngineParameters
from physics.thermodynamics.thermal_model import ThermalNetworkModel
from physics.thermodynamics.heat_balance import HeatBalanceModel
from physics.thermodynamics.temperature_response import TemperatureResponseModel


def test_thermal_time_constants():
    params = EngineParameters()
    resp_model = TemperatureResponseModel(params)
    tau = resp_model.calculate_time_constants()

    # Verify physical ordering: CHT heats fastest (smallest tau), then oil and coolant
    assert tau["tau_cylinder_head_s"] < tau["tau_engine_oil_s"]
    assert tau["tau_cylinder_head_s"] < tau["tau_engine_coolant_s"]
    assert 30.0 < tau["tau_cylinder_head_s"] < 80.0
    assert 80.0 < tau["tau_engine_oil_s"] < 350.0


def test_thermal_derivatives_direction():
    params = EngineParameters()
    model = ThermalNetworkModel(params)

    # Hot head (180 °C), cool coolant (60 °C), cold oil (50 °C) with full combustion heat
    d_cht, d_cool, d_oil = model.calculate_derivatives(
        t_cht_c=180.0,
        t_coolant_c=60.0,
        t_oil_c=50.0,
        q_dot_fuel_w=300000.0,  # ~132 kW power fuel rate
        t_friction_nm=80.0,
        rpm=3880.0,
        ambient_temp_c=15.0,
        ram_air_factor=1.0,
    )

    # Coolant and oil should be heating up rapidly
    assert d_cool > 0.0
    assert d_oil > 0.0


def test_oil_pressure_characteristics():
    params = EngineParameters()
    model = ThermalNetworkModel(params)

    # Zero RPM produces zero oil pressure
    p_zero = model.calculate_oil_pressure(rpm=0.0, oil_temp_c=20.0)
    assert p_zero == 0.0

    # Idle oil pressure must exceed statutory minimum (0.90 bar)
    p_idle = model.calculate_oil_pressure(rpm=890.0, oil_temp_c=80.0)
    assert p_idle >= params.min_oil_pressure_idle_bar

    # High RPM relief valve pressure clamping
    p_takeoff = model.calculate_oil_pressure(rpm=3880.0, oil_temp_c=90.0)
    assert p_takeoff <= params.max_oil_pressure_cold_bar
    assert p_takeoff >= params.min_oil_pressure_normal_bar


def test_first_law_heat_balance_audit():
    # Audit full takeoff power distribution:
    # 350 kW fuel energy -> 132 kW shaft + 70 kW radiator + 125 kW exhaust + 23 kW unaccounted (~6.5%)
    audit = HeatBalanceModel.audit_energy_balance(
        q_dot_fuel_w=350000.0,
        p_brake_w=132000.0,
        p_fric_w=28000.0,
        q_rad_out_w=70000.0,
        q_exhaust_w=125000.0,
    )

    assert audit["is_conserved"] is True
    assert audit["closure_error_pct"] < 8.0
