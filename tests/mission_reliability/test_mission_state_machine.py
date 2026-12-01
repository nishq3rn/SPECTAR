"""
Tests for Mission Assessment State Machine.
Verifies deterministic state evaluation, transition rationales, and safety guardrails.
"""

import pytest
from mission_reliability.assessment.mission_state import MissionAssessmentState, MissionStateMachine, default_state_machine


def test_state_machine_unavailable():
    sm = default_state_machine
    state, rationale = sm.determine_state(
        has_profile=False,
        is_profile_valid=False,
        has_health_assessment=False,
        is_indeterminate=False,
        has_elevated_concern=False,
        has_limitations=False,
    )
    assert state == MissionAssessmentState.ASSESSMENT_UNAVAILABLE


def test_state_machine_configuration_incomplete():
    sm = default_state_machine
    state, rationale = sm.determine_state(
        has_profile=True,
        is_profile_valid=False,
        has_health_assessment=True,
        is_indeterminate=False,
        has_elevated_concern=False,
        has_limitations=False,
    )
    assert state == MissionAssessmentState.CONFIGURATION_INCOMPLETE


def test_state_machine_indeterminate():
    sm = default_state_machine
    state, rationale = sm.determine_state(
        has_profile=True,
        is_profile_valid=True,
        has_health_assessment=True,
        is_indeterminate=True,
        has_elevated_concern=False,
        has_limitations=False,
    )
    assert state == MissionAssessmentState.INDETERMINATE
    assert "indeterminate" in rationale.lower()


def test_state_machine_elevated_concern():
    sm = default_state_machine
    state, rationale = sm.determine_state(
        has_profile=True,
        is_profile_valid=True,
        has_health_assessment=True,
        is_indeterminate=False,
        has_elevated_concern=True,
        has_limitations=False,
    )
    assert state == MissionAssessmentState.ELEVATED_CONCERN


def test_state_machine_assessment_available():
    sm = default_state_machine
    state, rationale = sm.determine_state(
        has_profile=True,
        is_profile_valid=True,
        has_health_assessment=True,
        is_indeterminate=False,
        has_elevated_concern=False,
        has_limitations=False,
    )
    assert state == MissionAssessmentState.ASSESSMENT_AVAILABLE
