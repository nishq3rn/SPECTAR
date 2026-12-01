"""
Tests for Mission Report Generation.
Verifies the standard 6-section structure, dictionary serialization, and markdown export.
"""

import pytest
from mission_reliability.reports.report_generator import MissionReportGenerator, default_report_generator
from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.mission_segment import MissionSegmentType, SegmentRequirements
from mission_reliability.assessment.mission_assessor import MissionAssessor, default_mission_assessor


def test_mission_report_generation():
    generator = default_report_generator
    assessor = default_mission_assessor

    prof = MissionProfile(
        mission_id="REP_TEST_MISSION",
        name="Report Test Patrol",
        platform_id="MALE_UAV_TEST",
        engine_config_id="CONFIG_AE330_BASELINE",
        version="1.0.0",
        segments=[
            SegmentRequirements(
                segment_type=MissionSegmentType.INGRESS_CRUISE,
                required_power_kw=85.0,
                maximum_duration_s=3600.0,
            )
        ],
        fuel_capacity_l=100.0,
    )

    assessment = assessor.assess_mission(profile=prof, engine_id="AE330_TEST_01")
    report = generator.generate_report(assessment=assessment, profile=prof)

    assert report.report_id.startswith("REP_")
    assert report.mission_info["mission_id"] == "REP_TEST_MISSION"

    # Verify structured dictionary
    d = report.to_dict()
    assert "mission_info" in d
    assert "engine_health_summary" in d
    assert "mission_relevant_analysis" in d
    assert "risk_contributors" in d
    assert "reliability_analysis" in d
    assert "final_assessment" in d

    # Verify markdown export
    md = report.to_markdown()
    assert "# PROJECT SPECTAR" in md
    assert "REP_TEST_MISSION" in md
