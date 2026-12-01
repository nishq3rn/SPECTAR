"""
Tests for Health Uncertainty Quantification and Epistemic Penalty Calculations.
"""

import pytest
from diagnostics.health.health_uncertainty import HealthUncertaintyEngine


def test_nominal_uncertainty():
    engine = HealthUncertaintyEngine()
    available = {
        "engine_speed_rpm",
        "manifold_pressure_bar",
        "oil_pressure_bar",
        "coolant_temperature_c",
        "fuel_flow_lph",
    }
    unc = engine.compute_uncertainty(
        available_sensors=available,
        degraded_sensors=set(),
        dataset_domain="AERO_PISTON",
    )

    assert unc["epistemic"] == 0.0
    assert unc["aleatoric"] == 0.02
    assert unc["margin_ehi"] < 2.0


def test_missing_sensor_and_cross_domain_epistemic_penalties():
    engine = HealthUncertaintyEngine()
    # Missing oil pressure and fuel flow; domain is automotive
    available = {"engine_speed_rpm", "coolant_temperature_c"}
    unc = engine.compute_uncertainty(
        available_sensors=available,
        degraded_sensors={"coolant_temperature_c"},
        dataset_domain="AUTOMOTIVE_ENGINE",
    )

    assert unc["epistemic"] > 0.40  # Significant penalty
    assert unc["margin_ehi"] > 8.0

    bounds = engine.compute_bounds(health_index=70.0, margin_ehi=unc["margin_ehi"])
    assert bounds["lower_bound"] < 70.0
    assert bounds["upper_bound"] > 70.0
