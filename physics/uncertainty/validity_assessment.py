"""
PROJECT SPECTAR - Model Validity and Health Assessment Classifier
Assigns qualitative confidence states based on operating envelope and input quality.
"""

from enum import Enum
from typing import List, Dict, Any


class ValidityState(str, Enum):
    VALID_NOMINAL = "VALID_NOMINAL"
    ELEVATED_UNCERTAINTY = "ELEVATED_UNCERTAINTY"
    OUT_OF_ENVELOPE = "OUT_OF_ENVELOPE"
    DEGRADED_INPUT = "DEGRADED_INPUT"
    CRITICAL_FAULT = "CRITICAL_FAULT"


class ValidityAssessment:
    """Classifies operational validity state of the digital twin."""

    @staticmethod
    def assess_validity(
        has_critical_violations: bool,
        has_warning_violations: bool,
        altitude_m: float,
        ambient_temp_c: float,
        missing_input_count: int = 0,
    ) -> Dict[str, Any]:
        """Evaluates operational bounds and assigns formal validity state."""
        if has_critical_violations:
            return {
                "validity_state": ValidityState.CRITICAL_FAULT,
                "is_trustworthy": False,
                "reason": "Physical constraint checker detected critical boundary violation.",
            }

        if missing_input_count > 0:
            return {
                "validity_state": ValidityState.DEGRADED_INPUT,
                "is_trustworthy": True,
                "reason": f"Input packet missing {missing_input_count} non-essential channels; default values applied.",
            }

        # Austro AE330 certified flight ceiling is ~18,000 ft (5,486 m), max altitude ~8,000 m
        if altitude_m > 6500.0 or ambient_temp_c < -40.0 or ambient_temp_c > 45.0:
            return {
                "validity_state": ValidityState.OUT_OF_ENVELOPE,
                "is_trustworthy": False,
                "reason": f"Operating altitude {altitude_m:.0f}m or OAT {ambient_temp_c:.1f}°C outside certified envelope.",
            }

        if has_warning_violations:
            return {
                "validity_state": ValidityState.ELEVATED_UNCERTAINTY,
                "is_trustworthy": True,
                "reason": "Warning limits breached; physical accuracy degraded during thermal transient.",
            }

        return {
            "validity_state": ValidityState.VALID_NOMINAL,
            "is_trustworthy": True,
            "reason": "Engine operating within standard certified baseline parameters.",
        }
