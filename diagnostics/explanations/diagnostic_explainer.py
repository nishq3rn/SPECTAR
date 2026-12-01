"""
PROJECT SPECTAR - Explainable Diagnostic Rationale Generator
Synthesizes transparent diagnostic rationales, physical causal chains,
and actionable engineering recommendations from multi-source evidence.
"""

from typing import Dict, List, Any, Optional
from diagnostics.health.health_state import EngineHealthAssessment
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis
from .evidence_summary import EvidenceSummaryGenerator


class DiagnosticExplainer:
    """Generates human-readable, auditable diagnostic narratives."""

    def __init__(self):
        self.summary_generator = EvidenceSummaryGenerator()

    def explain_hypothesis(self, hypothesis: FaultHypothesis) -> Dict[str, Any]:
        """Produces a comprehensive explanation for a specific fault hypothesis."""
        all_evidence = hypothesis.supporting_evidence + hypothesis.conflicting_evidence
        evidence_summary = self.summary_generator.generate_summary(all_evidence)

        # Build causal narrative
        narrative_parts = [
            f"Fault Hypothesis '{hypothesis.fault_name}' is currently {hypothesis.state.value} "
            f"with calibrated confidence {hypothesis.confidence:.1%}.",
            f"Subsystem '{hypothesis.subsystem.value}' evaluated with severity {hypothesis.severity.value}.",
            f"First detected at t={hypothesis.first_detected_timestamp:.1f}s and persisted across "
            f"{hypothesis.consecutive_frames_active} continuous frames.",
        ]

        if hypothesis.supporting_evidence:
            primary = max(hypothesis.supporting_evidence, key=lambda e: e.confidence * e.weight)
            narrative_parts.append(f"Key supporting indicator: {primary.description}")

        if hypothesis.conflicting_evidence:
            narrative_parts.append(
                f"Note: {len(hypothesis.conflicting_evidence)} conflicting evidence items observed, "
                f"moderating belief escalation."
            )

        narrative_parts.append(f"Recommended action: {hypothesis.recommended_action}")

        return {
            "hypothesis_id": hypothesis.hypothesis_id,
            "fault_code": hypothesis.fault_code,
            "fault_name": hypothesis.fault_name,
            "state": hypothesis.state.value,
            "confidence": round(hypothesis.confidence, 4),
            "explanation_narrative": " ".join(narrative_parts),
            "evidence_breakdown": evidence_summary,
            "recommended_action": hypothesis.recommended_action,
        }

    def explain_health_assessment(self, assessment: EngineHealthAssessment) -> Dict[str, Any]:
        """Explains the global engine health assessment and subsystem degradation."""
        degraded_subs = [
            sub for sub, score in assessment.subsystem_scores.items()
            if score.score < 85.0
        ]

        parts = [
            f"Engine '{assessment.engine_id}' overall health is {assessment.overall_state.value} "
            f"(Health Index: {assessment.health_index:.1f}/100, uncertainty margin +/-{assessment.uncertainty_bounds.get('margin_ehi', 0.0):.1f}).",
        ]

        if degraded_subs:
            parts.append(f"Primary subsystem degradation observed on: {', '.join(degraded_subs)}.")
        else:
            parts.append("All subsystems operating within normal thermodynamic limits.")

        if assessment.degradation_velocity_per_min < -2.0:
            parts.append(
                f"Warning: Health degradation velocity is {assessment.degradation_velocity_per_min:.2f} pts/min, "
                f"indicating active negative progression."
            )

        parts.append(f"Action: {assessment.recommended_action}")

        hypotheses_explanations = [
            self.explain_hypothesis(h) for h in assessment.active_hypotheses
        ]

        return {
            "assessment_id": assessment.assessment_id,
            "engine_id": assessment.engine_id,
            "health_index": assessment.health_index,
            "overall_state": assessment.overall_state.value,
            "narrative": " ".join(parts),
            "hypotheses_explanations": hypotheses_explanations,
            "subsystem_details": {
                k: v.to_dict() for k, v in assessment.subsystem_scores.items()
            },
        }


default_diagnostic_explainer = DiagnosticExplainer()
