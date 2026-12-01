"""
Tests for Power Margin Calculations.
Verifies surplus, deficit, relative percentage, and altitude lapse considerations.
"""

import pytest
from mission_reliability.performance.power_margin import PowerMarginCalculator, default_power_margin_calculator
from mission_reliability.performance.performance_estimator import EnginePerformanceEstimator, default_performance_estimator


def test_power_margin_surplus():
    calc = default_power_margin_calculator
    # Available = 120 kW, Required = 80 kW -> Surplus = +40 kW (+50%)
    res = calc.calculate_margin(available_power_kw=120.0, required_power_kw=80.0)
    assert res.is_sufficient is True
    assert res.absolute_margin_kw == 40.0
    assert res.relative_margin_percent == 50.0
    assert "Surplus" in res.provenance_notes


def test_power_margin_deficit():
    calc = default_power_margin_calculator
    # Available = 70 kW, Required = 90 kW -> Deficit = -20 kW (-22.2%)
    res = calc.calculate_margin(available_power_kw=70.0, required_power_kw=90.0)
    assert res.is_sufficient is False
    assert res.absolute_margin_kw == -20.0
    assert res.relative_margin_percent < 0.0
    assert "Deficit" in res.provenance_notes


def test_performance_estimator_altitude_lapse():
    estimator = default_performance_estimator
    # Below critical altitude (e.g. 2,000 m), with ISA ambient temperature (2.0 C), rated power should be maintained
    low_alt = estimator.estimate_available_power(altitude_m=2000.0, ambient_temp_c=2.0, is_takeoff=False)
    assert low_alt["altitude_factor"] == 1.0
    assert low_alt["available_power_kw"] == 126.0

    # Above critical altitude (e.g. 5,000 m, 2,000 m above 3,000 m), lapse should reduce available power
    high_alt = estimator.estimate_available_power(altitude_m=5000.0, is_takeoff=False)
    assert high_alt["available_power_kw"] < 126.0
    assert high_alt["altitude_factor"] < 1.0
