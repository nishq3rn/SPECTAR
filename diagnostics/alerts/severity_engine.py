"""
PROJECT SPECTAR - Diagnostic Severity Engine
Determines the operational alert level (INFO, ADVISORY, CAUTION, WARNING, EMERGENCY)
based on hypothesis state, inherent fault criticality, and rate of degradation.
"""

from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity


class SeverityEngine:
    """Calculates operational alert severity according to aerospace risk criteria."""

    @staticmethod
    def determine_severity(
        hypothesis: FaultHypothesis,
        degradation_velocity_per_min: float = 0.0,
    ) -> FaultSeverity:
        base_sev = hypothesis.severity

        # Emergency faults (e.g. oil pressure collapse) are ALWAYS EMERGENCY once EVALUATING or CONFIRMED
        if base_sev == FaultSeverity.EMERGENCY and hypothesis.state in (
            HypothesisState.EVALUATING,
            HypothesisState.CONFIRMED_BY_EVIDENCE,
            HypothesisState.CONFIRMED_BY_GROUND_TRUTH,
        ):
            return FaultSeverity.EMERGENCY

        # If hypothesis is only SUSPECTED, downgrade alert level to prevent false panics
        if hypothesis.state == HypothesisState.SUSPECTED:
            if base_sev in (FaultSeverity.EMERGENCY, FaultSeverity.CRITICAL, FaultSeverity.WARNING):
                return FaultSeverity.ADVISORY
            return FaultSeverity.INFO

        # If rapid degradation velocity is active (< -5 pts/min), escalate severity by 1 step
        if degradation_velocity_per_min <= -5.0:
            escalations = {
                FaultSeverity.INFO: FaultSeverity.ADVISORY,
                FaultSeverity.ADVISORY: FaultSeverity.CAUTION,
                FaultSeverity.CAUTION: FaultSeverity.WARNING,
                FaultSeverity.WARNING: FaultSeverity.CRITICAL,
                FaultSeverity.CRITICAL: FaultSeverity.EMERGENCY,
                FaultSeverity.EMERGENCY: FaultSeverity.EMERGENCY,
            }
            return escalations.get(base_sev, base_sev)

        return base_sev


default_severity_engine = SeverityEngine()
