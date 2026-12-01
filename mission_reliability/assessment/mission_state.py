"""
PROJECT SPECTAR - Mission Assessment State Machine
Defines valid lifecycle states for mission assessments without producing invalid 'Mission Safe'
claims or authorizing flights.
"""

from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


class MissionAssessmentState(str, Enum):
    ASSESSMENT_UNAVAILABLE = "ASSESSMENT_UNAVAILABLE"
    CONFIGURATION_INCOMPLETE = "CONFIGURATION_INCOMPLETE"
    ASSESSMENT_IN_PROGRESS = "ASSESSMENT_IN_PROGRESS"
    ASSESSMENT_AVAILABLE = "ASSESSMENT_AVAILABLE"
    ASSESSMENT_WITH_LIMITATIONS = "ASSESSMENT_WITH_LIMITATIONS"
    ELEVATED_CONCERN = "ELEVATED_CONCERN"
    INDETERMINATE = "INDETERMINATE"


class MissionStateMachine:
    """Evaluates valid transitions for mission operational assessment states."""

    @staticmethod
    def determine_state(
        has_profile: bool,
        is_profile_valid: bool,
        has_health_assessment: bool,
        is_indeterminate: bool,
        has_elevated_concern: bool,
        has_limitations: bool,
    ) -> Tuple[MissionAssessmentState, str]:
        """
        Determines the current mission assessment state and associated engineering rationale.
        """
        if not has_profile:
            return (
                MissionAssessmentState.ASSESSMENT_UNAVAILABLE,
                "No mission profile loaded or configured. Assessment cannot proceed.",
            )

        if not is_profile_valid:
            return (
                MissionAssessmentState.CONFIGURATION_INCOMPLETE,
                "Mission profile failed validation checks (e.g. missing segments or invalid limits).",
            )

        if not has_health_assessment:
            return (
                MissionAssessmentState.ASSESSMENT_UNAVAILABLE,
                "Engine health assessment telemetry is unavailable.",
            )

        if is_indeterminate:
            return (
                MissionAssessmentState.INDETERMINATE,
                "Assessment is indeterminate due to cross-domain dataset, high epistemic uncertainty, or severe sensor starvation.",
            )

        if has_elevated_concern:
            return (
                MissionAssessmentState.ELEVATED_CONCERN,
                "Elevated concern: Active critical or emergency fault detected. Operational constraints or abort required.",
            )

        if has_limitations:
            return (
                MissionAssessmentState.ASSESSMENT_WITH_LIMITATIONS,
                "Assessment available with limitations (e.g. missing aircraft fuel tank capacity or cautionary residual drift).",
            )

        return (
            MissionAssessmentState.ASSESSMENT_AVAILABLE,
            "Mission assessment available. All segments evaluated against current engine health telemetry.",
        )


default_state_machine = MissionStateMachine()
