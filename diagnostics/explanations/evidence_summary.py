"""
PROJECT SPECTAR - Evidence Attribution Summary
Generates structured breakdowns of contributing evidence items, relative weights,
and primary drivers of diagnostic decisions.
"""

from typing import Dict, List, Any
from diagnostics.evidence.evidence_schema import DiagnosticEvidenceItem, EvidencePolarity


class EvidenceSummaryGenerator:
    """Produces structured evidence breakdowns for diagnostic transparency."""

    @staticmethod
    def generate_summary(evidence_items: List[DiagnosticEvidenceItem]) -> Dict[str, Any]:
        supporting = [e for e in evidence_items if e.polarity == EvidencePolarity.SUPPORTING]
        conflicting = [e for e in evidence_items if e.polarity == EvidencePolarity.CONFLICTING]

        total_weight = sum(e.weight for e in evidence_items) or 1.0

        support_breakdown = [
            {
                "evidence_id": e.evidence_id,
                "source": e.source_type.value,
                "confidence": round(e.confidence, 3),
                "weight_fraction": round(e.weight / total_weight, 3),
                "description": e.description,
            }
            for e in supporting
        ]

        conflict_breakdown = [
            {
                "evidence_id": e.evidence_id,
                "source": e.source_type.value,
                "confidence": round(e.confidence, 3),
                "weight_fraction": round(e.weight / total_weight, 3),
                "description": e.description,
            }
            for e in conflicting
        ]

        return {
            "total_evidence_count": len(evidence_items),
            "supporting_count": len(supporting),
            "conflicting_count": len(conflicting),
            "supporting_evidence": support_breakdown,
            "conflicting_evidence": conflict_breakdown,
        }
