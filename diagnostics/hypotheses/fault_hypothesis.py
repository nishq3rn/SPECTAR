"""
PROJECT SPECTAR - Fault Hypothesis Model
Represents an evolving diagnostic hypothesis regarding engine degradation or failure modes.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid

from diagnostics.evidence.evidence_schema import DiagnosticEvidenceItem
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType


class HypothesisState(str, Enum):
    SUSPECTED = "SUSPECTED"                 # Initial trigger, single or weak evidence
    EVALUATING = "EVALUATING"               # Sustained evidence, undergoing temporal validation
    CONFIRMED_BY_EVIDENCE = "CONFIRMED_BY_EVIDENCE" # Multi-source consensus verified
    CONFIRMED_BY_GROUND_TRUTH = "CONFIRMED_BY_GROUND_TRUTH" # Teardown / explicit ground truth
    DISMISSED = "DISMISSED"                 # Evidence decayed, conflicting data cleared hypothesis


@dataclass
class FaultHypothesis:
    """Active diagnostic hypothesis tracked over time."""
    hypothesis_id: str
    fault_code: str
    fault_name: str
    subsystem: SubsystemType
    severity: FaultSeverity
    state: HypothesisState
    confidence: float                       # Current calibrated confidence [0.0, 1.0]
    peak_confidence: float
    first_detected_timestamp: float
    last_updated_timestamp: float
    consecutive_frames_active: int = 1
    supporting_evidence: List[DiagnosticEvidenceItem] = field(default_factory=list)
    conflicting_evidence: List[DiagnosticEvidenceItem] = field(default_factory=list)
    recommended_action: str = ""
    notes: List[str] = field(default_factory=list)

    @classmethod
    def create(
        cls,
        fault_code: str,
        fault_name: str,
        subsystem: SubsystemType,
        severity: FaultSeverity,
        initial_confidence: float,
        timestamp: float,
        evidence: Optional[List[DiagnosticEvidenceItem]] = None,
        recommended_action: str = "",
        hypothesis_id: Optional[str] = None,
    ) -> "FaultHypothesis":
        hid = hypothesis_id or f"HYP_{fault_code}_{uuid.uuid4().hex[:8].upper()}"
        sup = [e for e in (evidence or []) if e.polarity.value == "SUPPORTING"]
        con = [e for e in (evidence or []) if e.polarity.value == "CONFLICTING"]
        return cls(
            hypothesis_id=hid,
            fault_code=fault_code,
            fault_name=fault_name,
            subsystem=subsystem,
            severity=severity,
            state=HypothesisState.SUSPECTED,
            confidence=initial_confidence,
            peak_confidence=initial_confidence,
            first_detected_timestamp=timestamp,
            last_updated_timestamp=timestamp,
            consecutive_frames_active=1,
            supporting_evidence=sup,
            conflicting_evidence=con,
            recommended_action=recommended_action,
            notes=[f"Hypothesis created with initial confidence {initial_confidence:.1%}."],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "fault_code": self.fault_code,
            "fault_name": self.fault_name,
            "subsystem": self.subsystem.value,
            "severity": self.severity.value,
            "state": self.state.value,
            "confidence": round(self.confidence, 4),
            "peak_confidence": round(self.peak_confidence, 4),
            "first_detected_timestamp": self.first_detected_timestamp,
            "last_updated_timestamp": self.last_updated_timestamp,
            "consecutive_frames_active": self.consecutive_frames_active,
            "supporting_evidence_count": len(self.supporting_evidence),
            "conflicting_evidence_count": len(self.conflicting_evidence),
            "recommended_action": self.recommended_action,
            "notes": self.notes,
        }
