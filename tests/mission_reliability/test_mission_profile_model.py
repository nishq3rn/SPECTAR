"""
Tests for Mission Profile Model and Profile Validation.
Verifies segment definitions, time and power bounds, and serialization.
"""

import pytest
from mission_reliability.profiles.mission_segment import MissionSegmentType, SegmentRequirements
from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.profile_validator import ProfileValidator, default_profile_validator


def test_mission_profile_creation_and_serialization():
    seg1 = SegmentRequirements(
        segment_type=MissionSegmentType.TAKEOFF,
        required_power_kw=125.0,
        maximum_duration_s=180.0,
        altitude_m=500.0,
        criticality="CRITICAL",
    )
    seg2 = SegmentRequirements(
        segment_type=MissionSegmentType.INGRESS_CRUISE,
        required_power_kw=85.0,
        maximum_duration_s=3600.0,
        altitude_m=3000.0,
        criticality="MEDIUM",
    )

    prof = MissionProfile(
        mission_id="TEST_MISSION_01",
        name="Test Surveillance Profile",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[seg1, seg2],
        fuel_capacity_l=100.0,
        cruise_speed_kmh=220.0,
    )

    assert prof.total_planned_duration_s == 3780.0
    p_dict = prof.to_dict()
    assert p_dict["mission_id"] == "TEST_MISSION_01"
    assert len(p_dict["segments"]) == 2

    reconstructed = MissionProfile.from_dict(p_dict)
    assert reconstructed.mission_id == prof.mission_id
    assert reconstructed.total_planned_duration_s == 3780.0
    assert reconstructed.segments[0].segment_type == MissionSegmentType.TAKEOFF


def test_profile_validator_valid():
    validator = ProfileValidator()
    prof = MissionProfile(
        mission_id="VALID_MISSION",
        name="Valid Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[
            SegmentRequirements(
                segment_type=MissionSegmentType.TAKEOFF,
                required_power_kw=130.0,
                maximum_duration_s=240.0,
            ),
            SegmentRequirements(
                segment_type=MissionSegmentType.INGRESS_CRUISE,
                required_power_kw=80.0,
                maximum_duration_s=1800.0,
            ),
        ],
    )
    res = validator.validate_profile(prof)
    assert res.is_valid is True
    assert len(res.errors) == 0


def test_profile_validator_exceeding_takeoff_power():
    validator = ProfileValidator()
    prof = MissionProfile(
        mission_id="OVERPOWER_MISSION",
        name="Overpower Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[
            SegmentRequirements(
                segment_type=MissionSegmentType.TAKEOFF,
                required_power_kw=145.0,  # Certified limit is 132 kW
                maximum_duration_s=120.0,
            )
        ],
    )
    res = validator.validate_profile(prof)
    assert res.is_valid is False
    assert any("Takeoff power requirement" in err for err in res.errors)


def test_profile_validator_exceeding_takeoff_duration():
    validator = ProfileValidator()
    prof = MissionProfile(
        mission_id="OVERTIME_MISSION",
        name="Overtime Flight",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[
            SegmentRequirements(
                segment_type=MissionSegmentType.TAKEOFF,
                required_power_kw=130.0,
                maximum_duration_s=400.0,  # 5 min limit is 300 s
            )
        ],
    )
    res = validator.validate_profile(prof)
    assert res.is_valid is False
    assert any("Takeoff segment duration" in err for err in res.errors)
