"""
Tests for Endurance Analysis and Remaining Flight Time.
Verifies configured vs unconfigured airframe fuel capacities and budget comparisons.
"""

import pytest
from mission_reliability.fuel.endurance_estimator import EnduranceEstimator, default_endurance_estimator
from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.mission_segment import MissionSegmentType, SegmentRequirements


def test_endurance_unconfigured_airframe_capacity():
    estimator = default_endurance_estimator
    result = estimator.evaluate_endurance(
        current_fuel_flow_lph=28.0,
        total_consumed_liters=45.0,
        initial_fuel_capacity_l=None,  # Not provided
    )
    assert result["fuel_capacity_status"] == "UNAVAILABLE"
    assert result["remaining_endurance_hours"] is None
    assert "not configured" in result["assumptions_and_limitations"]


def test_endurance_configured_airframe_capacity():
    estimator = default_endurance_estimator
    # 100 L tank, 20 L consumed -> 80 L left. Reserve = 20 L -> 60 L usable.
    # At 30 L/h -> exactly 2.0 hours (120 minutes)
    result = estimator.evaluate_endurance(
        current_fuel_flow_lph=30.0,
        total_consumed_liters=20.0,
        initial_fuel_capacity_l=100.0,
        reserve_fuel_l=20.0,
    )
    assert result["fuel_capacity_status"] == "CONFIGURED"
    assert result["remaining_fuel_liters"] == 80.0
    assert result["remaining_endurance_hours"] == 2.0
    assert result["remaining_endurance_minutes"] == 120.0


def test_profile_budget_comparison():
    estimator = default_endurance_estimator
    prof = MissionProfile(
        mission_id="BUDGET_TEST",
        name="Budget Test Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[
            SegmentRequirements(
                segment_type=MissionSegmentType.INGRESS_CRUISE,
                required_power_kw=85.0,
                maximum_duration_s=7200.0,  # 2 hours
            )
        ],
    )
    # Total planned duration is 7200 s. Suppose at 3600 s (halfway), expected is half planned fuel.
    res = estimator.compare_against_profile_budget(
        profile=prof,
        actual_consumed_liters=15.0,
        elapsed_time_s=3600.0,
    )
    assert res["mission_id"] == "BUDGET_TEST"
    assert "is_excessive_consumption" in res
