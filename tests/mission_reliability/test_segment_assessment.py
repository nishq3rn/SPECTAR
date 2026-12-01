"""
Tests for Segment-Aware Mission Assessment.
Verifies segment-level impact mapping, power margin, and thermal constraints.
"""

import pytest
from mission_reliability.profiles.mission_segment import MissionSegmentType, SegmentRequirements
from mission_reliability.impact.impact_mapper import HealthImpactMapper, default_impact_mapper
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import SubsystemType, FaultSeverity


def test_segment_assessment_nominal():
    mapper = default_impact_mapper
    segment = SegmentRequirements(
        segment_type=MissionSegmentType.INGRESS_CRUISE,
        required_power_kw=85.0,
        maximum_duration_s=3600.0,
        altitude_m=3000.0,
    )
    # No active hypotheses
    result = mapper.evaluate_segment_impacts(segment=segment, active_hypotheses=[])

    assert result.is_constrained is False
    assert result.highest_severity == "NOMINAL"
    assert len(result.active_impacts) == 0


def test_segment_assessment_constrained_by_turbo_fault():
    mapper = default_impact_mapper
    segment = SegmentRequirements(
        segment_type=MissionSegmentType.CLIMB,
        required_power_kw=115.0,
        maximum_duration_s=1200.0,
        altitude_m=5000.0,
    )

    hyp = FaultHypothesis.create(
        fault_code="FAULT_INTAKE_RESTRICTION",
        fault_name="Intake Airpath Restriction",
        subsystem=SubsystemType.INDUCTION,
        severity=FaultSeverity.WARNING,
        initial_confidence=0.88,
        timestamp=100.0,
        recommended_action="Inspect intake filter",
    )
    hyp.state = HypothesisState.CONFIRMED_BY_EVIDENCE

    result = mapper.evaluate_segment_impacts(segment=segment, active_hypotheses=[hyp])

    assert result.is_constrained is True
    assert result.highest_severity in ["WARNING", "CRITICAL", "CAUTION"]
    assert len(result.active_impacts) > 0
    assert any("power" in c.lower() or "climb" in c.lower() or "takeoff" in c.lower() for c in result.recommended_constraints)
