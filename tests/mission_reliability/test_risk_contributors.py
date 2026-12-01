"""
Tests for Mission Risk Contributor Data Structures.
Verifies contributor creation, serialization, subsystem attribution, and persistence.
"""

import pytest
from mission_reliability.risk.risk_contributors import MissionRiskContributor


def test_risk_contributor_creation():
    rc = MissionRiskContributor.create(
        title="Coolant Temperature Elevated",
        description="Coolant temp reached 102 C under cruise load",
        related_subsystem="COOLING",
        evidence_source="SENS_COOL_01",
        persistence_seconds=180.0,
        affected_segments=["CLIMB", "CRUISE"],
        potential_mission_relevance="May limit continuous power on climb",
        uncertainty_level="LOW",
        assessment_limitations="Ambient temperature assumed standard ISA",
    )

    assert rc.contributor_id.startswith("RC_")
    assert rc.related_subsystem == "COOLING"
    assert "CLIMB" in rc.affected_segments
    assert rc.persistence_seconds == 180.0

    d = rc.to_dict()
    assert d["title"] == "Coolant Temperature Elevated"
    assert d["uncertainty_level"] == "LOW"
