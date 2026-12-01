"""
Tests for Fuel Consumption Integration.
Verifies trapezoidal numerical integration, unit conversions, and average flow rates.
"""

import pytest
from mission_reliability.fuel.fuel_consumption import FuelConsumptionIntegrator, default_fuel_integrator


def test_fuel_consumption_constant_flow():
    integrator = default_fuel_integrator
    # 3600 seconds (1 hour) at constant 30 L/h
    timestamps = [0.0, 1800.0, 3600.0]
    flow_rates = [30.0, 30.0, 30.0]

    result = integrator.integrate_flow_series(timestamps, flow_rates)
    # Expected exactly 30.0 liters consumed
    assert abs(result["fuel_consumed_liters"] - 30.0) < 1e-3
    assert result["duration_seconds"] == 3600.0
    assert abs(result["average_flow_lph"] - 30.0) < 1e-3
    # Mass in kg = 30.0 * 0.84 = 25.2 kg
    assert abs(result["fuel_consumed_kg"] - 25.2) < 1e-3


def test_fuel_consumption_varying_flow():
    integrator = default_fuel_integrator
    # Linear ramp from 20 to 40 L/h over 3600 s: avg 30 L/h -> 30 L
    timestamps = [0.0, 3600.0]
    flow_rates = [20.0, 40.0]

    result = integrator.integrate_flow_series(timestamps, flow_rates)
    assert abs(result["fuel_consumed_liters"] - 30.0) < 1e-3
    assert abs(result["average_flow_lph"] - 30.0) < 1e-3


def test_unit_conversions():
    integrator = FuelConsumptionIntegrator(fuel_density_kg_m3=840.0)
    # 36 L/h -> (36 * 0.84) / 3600 = 0.0084 kg/s
    flow_kg_s = integrator.convert_lph_to_kg_s(36.0)
    assert abs(flow_kg_s - 0.0084) < 1e-6
    reconverted = integrator.convert_kg_s_to_lph(flow_kg_s)
    assert abs(reconverted - 36.0) < 1e-6
