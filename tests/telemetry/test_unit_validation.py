"""
PROJECT SPECTAR - Test Telemetry Unit Conversion
Verifies SI and aero-standard unit conversions (PSI->bar, kPa->bar, F->C, K->C, GPH->LPH, knots->mps).
"""

import pytest
import math
from telemetry.ingestion.unit_validator import UnitValidator


def test_pressure_conversion_to_bar():
    # 14.5038 PSI ~ 1.0 bar
    val, unit, converted = UnitValidator.convert_to_canonical("oil_pressure_bar", 14.5038, "psi")
    assert converted is True
    assert unit == "bar"
    assert pytest.approx(val, 0.01) == 1.0

    # 100 kPa = 1.0 bar
    val_kpa, unit_kpa, conv_kpa = UnitValidator.convert_to_canonical("manifold_pressure_bar", 100.0, "kpa")
    assert conv_kpa is True
    assert unit_kpa == "bar"
    assert pytest.approx(val_kpa, 0.01) == 1.0


def test_temperature_conversion_to_celsius():
    # 212 F = 100 C
    val, unit, converted = UnitValidator.convert_to_canonical("coolant_temperature_c", 212.0, "F")
    assert converted is True
    assert unit == "celsius"
    assert pytest.approx(val, 0.01) == 100.0

    # 32 F = 0 C
    val_0, _, _ = UnitValidator.convert_to_canonical("oil_temperature_c", 32.0, "fahrenheit")
    assert pytest.approx(val_0, 0.01) == 0.0

    # 300 K ~ 26.85 C
    val_k, _, _ = UnitValidator.convert_to_canonical("ambient_temperature_c", 300.0, "K")
    assert pytest.approx(val_k, 0.01) == 26.85


def test_fuel_flow_conversion_to_lph():
    # 10 US GPH ~ 37.85 LPH
    val, unit, converted = UnitValidator.convert_to_canonical("fuel_flow_lph", 10.0, "gph")
    assert converted is True
    assert unit == "lph"
    assert pytest.approx(val, 0.1) == 37.85


def test_airspeed_conversion_to_mps():
    # 100 knots ~ 51.44 m/s
    val, unit, converted = UnitValidator.convert_to_canonical("indicated_airspeed_mps", 100.0, "knots")
    assert converted is True
    assert unit == "mps"
    assert pytest.approx(val, 0.1) == 51.44


def test_angular_velocity_conversion_to_rpm():
    # 200 rad/s = 200 * 60 / (2 * pi) ~ 1909.86 rpm
    val, unit, converted = UnitValidator.convert_to_canonical("engine_speed_rpm", 200.0, "rad/s")
    assert converted is True
    assert unit == "rpm"
    assert pytest.approx(val, 0.5) == 1909.9


def test_throttle_ratio_to_percent():
    val, unit, converted = UnitValidator.convert_to_canonical("throttle_pct", 0.75, "ratio")
    assert converted is True
    assert unit == "pct"
    assert pytest.approx(val, 0.1) == 75.0
