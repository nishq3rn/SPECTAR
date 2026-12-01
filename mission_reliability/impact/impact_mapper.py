"""
PROJECT SPECTAR - Engine-Health-to-Mission Impact Mapper
Maps active diagnostic hypotheses and health assessments to operational mission constraints
per segment.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from .health_impact_registry import HealthImpactRegistry, default_health_impact_registry, HealthImpactDefinition
from mission_reliability.profiles.mission_segment import SegmentRequirements
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.health.health_state import EngineHealthAssessment


@dataclass
class SegmentImpactResult:
    """Evaluated mission impact on a specific flight segment."""
    segment_id: str
    segment_name: str
    is_constrained: bool
    highest_severity: str
    active_impacts: List[Dict[str, Any]]
    recommended_constraints: List[str]
    engineering_explanations: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_id": self.segment_id,
            "segment_name": self.segment_name,
            "is_constrained": self.is_constrained,
            "highest_severity": self.highest_severity,
            "active_impacts": self.active_impacts,
            "recommended_constraints": self.recommended_constraints,
            "engineering_explanations": self.engineering_explanations,
        }


class HealthImpactMapper:
    """Translates engine health evidence into mission constraints."""

    def __init__(self, registry: Optional[HealthImpactRegistry] = None):
        self.registry = registry or default_health_impact_registry

    def evaluate_segment_impacts(
        self,
        segment: SegmentRequirements,
        active_hypotheses: List[FaultHypothesis],
        health_assessment: Optional[EngineHealthAssessment] = None,
    ) -> SegmentImpactResult:
        """
        Determines which active hypotheses impose operational constraints on the given segment.
        """
        active_impacts = []
        constraints = []
        explanations = []
        highest_sev = "NOMINAL"

        sev_rank = {"NOMINAL": 0, "INFO": 1, "ADVISORY": 2, "CAUTION": 3, "WARNING": 4, "CRITICAL": 5, "EMERGENCY": 6}

        seg_type_str = segment.segment_type.value

        for hyp in active_hypotheses:
            if hyp.state == HypothesisState.DISMISSED:
                continue

            impact_def = self.registry.get_by_fault_code(hyp.fault_code)
            if not impact_def:
                continue

            # Check if this segment is affected
            affects_all = "ALL_SEGMENTS" in impact_def.affected_segments
            affects_this = seg_type_str in impact_def.affected_segments

            if affects_all or affects_this:
                # Update highest severity
                current_sev = impact_def.severity_level
                if sev_rank.get(current_sev, 0) > sev_rank.get(highest_sev, 0):
                    highest_sev = current_sev

                impact_record = {
                    "fault_code": hyp.fault_code,
                    "fault_name": hyp.fault_name,
                    "subsystem": impact_def.subsystem,
                    "impact_type": impact_def.impact_type.value,
                    "hypothesis_state": hyp.state.value,
                    "confidence": hyp.confidence,
                    "constraint": impact_def.operational_constraint,
                    "rationale": impact_def.engineering_rationale,
                }
                active_impacts.append(impact_record)
                constraints.append(f"[{hyp.fault_name}] {impact_def.operational_constraint}")
                explanations.append(f"[{hyp.fault_name}] {impact_def.engineering_rationale}")

        is_constrained = len(active_impacts) > 0

        return SegmentImpactResult(
            segment_id=segment.segment_id,
            segment_name=segment.name,
            is_constrained=is_constrained,
            highest_severity=highest_sev,
            active_impacts=active_impacts,
            recommended_constraints=constraints,
            engineering_explanations=explanations,
        )


default_impact_mapper = HealthImpactMapper()
