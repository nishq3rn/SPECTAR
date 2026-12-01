"""
PROJECT SPECTAR - Diagnostic Evidence Subsystem
"""

from .evidence_schema import (
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
    DiagnosticEvidenceItem,
)
from .evidence_provenance import ProvenanceBuilder
from .evidence_validator import EvidenceValidator, default_evidence_validator
from .evidence_collector import EvidenceCollector, default_evidence_collector

__all__ = [
    "EvidenceSourceType",
    "EvidencePolarity",
    "EvidenceProvenance",
    "DiagnosticEvidenceItem",
    "ProvenanceBuilder",
    "EvidenceValidator",
    "default_evidence_validator",
    "EvidenceCollector",
    "default_evidence_collector",
]
