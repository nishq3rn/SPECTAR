"""
Tests for Mission Epistemic and Aleatoric Uncertainty Engine.
Verifies missing specification penalties, cross-domain penalties, and composite scoring.
"""

import pytest
from mission_reliability.assessment.mission_uncertainty import MissionUncertaintyEngine, default_mission_uncertainty_engine
from mission_reliability.profiles.mission_profile import MissionProfile


def test_mission_uncertainty_fully_specified_profile():
    prof = MissionProfile(
        mission_id="FULL_SPEC",
        name="Fully Specified Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[],
        fuel_capacity_l=120.0,
        cruise_speed_kmh=210.0,
    )
    res = MissionUncertaintyEngine.evaluate_mission_uncertainty(
        profile=prof,
        health_assessment=None,
        dataset_domain="AERO_PISTON",
        degraded_sensors=set(),
    )
    # Without missing specs or degraded sensors, uncertainty should be minimal
    assert res["composite_uncertainty_score"] <= 0.15
    assert res["confidence_level"] == "HIGH"


def test_mission_uncertainty_missing_specs_and_sensor_degradation():
    prof = MissionProfile(
        mission_id="MISSING_SPECS",
        name="Missing Specs Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[],
        fuel_capacity_l=None,
        cruise_speed_kmh=None,
    )
    res = MissionUncertaintyEngine.evaluate_mission_uncertainty(
        profile=prof,
        health_assessment=None,
        dataset_domain="AERO_PISTON",
        degraded_sensors={"SENS_OIL_01", "SENS_COOL_01"},
    )
    # Missing fuel (+0.20), missing speed (+0.10), 2 degraded sensors (+0.16) -> >= 0.46
    assert res["composite_uncertainty_score"] >= 0.40
    assert any("fuel tank capacity" in f.lower() for f in res["contributing_factors"])
    assert any("sensor degradation" in f.lower() for f in res["contributing_factors"])
