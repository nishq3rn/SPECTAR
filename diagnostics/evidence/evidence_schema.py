"""
PROJECT SPECTAR - Diagnostic Evidence Schema
Structured definitions for multi-source diagnostic evidence items, source types,
polarities, and provenance tracking.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid


class EvidenceSourceType(str, Enum):
    SENSOR_QUALITY = "SENSOR_QUALITY"
    PHYSICS_RESIDUAL = "PHYSICS_RESIDUAL"
    AI_FAULT_CLASSIFIER = "AI_FAULT_CLASSIFIER"
    AI_ANOMALY_DETECTOR = "AI_ANOMALY_DETECTOR"
    OPERATING_CONDITION = "OPERATING_CONDITION"


class EvidencePolarity(str, Enum):
    SUPPORTING = "SUPPORTING"       # Confirms or indicates presence of fault
    CONFLICTING = "CONFLICTING"     # Contradicts presence of fault (normal physical behavior)
    NEUTRAL = "NEUTRAL"             # Inconclusive or ambient baseline


@dataclass
class EvidenceProvenance:
    """Lineage and audit metadata for a piece of diagnostic evidence."""
    source_identifier: str          # Sensor ID, Model ID, or Equation Ref
    timestamp: float                # Measurement epoch timestamp
    feature_names: List[str] = field(default_factory=list)
    raw_values: Dict[str, float] = field(default_factory=dict)
    model_version: Optional[str] = None
    dataset_domain: str = "AERO_PISTON"
    formula_reference: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_identifier": self.source_identifier,
            "timestamp": self.timestamp,
            "feature_names": self.feature_names,
            "raw_values": self.raw_values,
            "model_version": self.model_version,
            "dataset_domain": self.dataset_domain,
            "formula_reference": self.formula_reference,
        }


@dataclass
class DiagnosticEvidenceItem:
    """Individual atomic piece of diagnostic evidence."""
    evidence_id: str
    target_fault: str               # Fault code this evidence pertains to
    source_type: EvidenceSourceType
    polarity: EvidencePolarity
    confidence: float               # Confidence [0.0, 1.0]
    weight: float                   # Fusion weight [0.0, 1.0]
    description: str
    provenance: EvidenceProvenance
    is_valid: bool = True
    invalidation_reason: Optional[str] = None
    created_at: float = field(default_factory=time.time)

    @classmethod
    def create(
        cls,
        target_fault: str,
        source_type: EvidenceSourceType,
        polarity: EvidencePolarity,
        confidence: float,
        weight: float,
        description: str,
        provenance: EvidenceProvenance,
        evidence_id: Optional[str] = None,
    ) -> "DiagnosticEvidenceItem":
        return cls(
            evidence_id=evidence_id or f"EVID_{uuid.uuid4().hex[:12].upper()}",
            target_fault=target_fault,
            source_type=source_type,
            polarity=polarity,
            confidence=max(0.0, min(1.0, confidence)),
            weight=max(0.0, min(1.0, weight)),
            description=description,
            provenance=provenance,
            is_valid=True,
            invalidation_reason=None,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "target_fault": self.target_fault,
            "source_type": self.source_type.value,
            "polarity": self.polarity.value,
            "confidence": round(self.confidence, 4),
            "weight": round(self.weight, 4),
            "description": self.description,
            "is_valid": self.is_valid,
            "invalidation_reason": self.invalidation_reason,
            "provenance": self.provenance.to_dict(),
            "created_at": self.created_at,
        }
