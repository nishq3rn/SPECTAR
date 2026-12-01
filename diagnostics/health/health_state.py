"""
PROJECT SPECTAR - Engine Health State & Assessment Data Models
Data representations for comprehensive engine health evaluations.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid

from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis


class EngineHealthState(str, Enum):
    NORMAL = "NORMAL"           # Nominal operation within certified flight boundaries (85-100)
    ADVISORY = "ADVISORY"       # Minor observable residuals or single non-critical degradation (70-84)
    DEGRADED = "DEGRADED"       # Noticeable thermodynamic or hydraulic degradation (55-69)
    ANOMALOUS = "ANOMALOUS"     # Substantial multi-source abnormal convergence (40-54)
    CRITICAL = "CRITICAL"       # Severe mechanical or thermal risk; immediate action required (<40)


@dataclass
class SubsystemHealthScore:
    """Individual subsystem health evaluation."""
    subsystem: str
    score: float                # 0.0 to 100.0
    status: EngineHealthState
    degrading_factors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subsystem": self.subsystem,
            "score": round(self.score, 2),
            "status": self.status.value,
            "degrading_factors": self.degrading_factors,
        }


@dataclass
class EngineHealthAssessment:
    """Master engine health report combining all diagnostic layers."""
    assessment_id: str
    engine_id: str
    timestamp: float
    health_index: float                     # Composite score [0.0, 100.0]
    overall_state: EngineHealthState
    uncertainty_bounds: Dict[str, float]    # lower_bound, upper_bound, epistemic, aleatoric
    subsystem_scores: Dict[str, SubsystemHealthScore]
    active_hypotheses: List[FaultHypothesis]
    degradation_velocity_per_min: float     # Rate of change d(EHI)/dt per minute
    diagnostic_summary: str
    recommended_action: str
    provenance_reference: Dict[str, Any]    # Lineage links to telemetry message and twin snapshot
    created_at: float = field(default_factory=time.time)

    @classmethod
    def create(
        cls,
        engine_id: str,
        timestamp: float,
        health_index: float,
        overall_state: EngineHealthState,
        uncertainty_bounds: Dict[str, float],
        subsystem_scores: Dict[str, SubsystemHealthScore],
        active_hypotheses: List[FaultHypothesis],
        degradation_velocity_per_min: float,
        diagnostic_summary: str,
        recommended_action: str,
        provenance_reference: Dict[str, Any],
        assessment_id: Optional[str] = None,
    ) -> "EngineHealthAssessment":
        aid = assessment_id or f"EHA_{engine_id}_{uuid.uuid4().hex[:8].upper()}"
        return cls(
            assessment_id=aid,
            engine_id=engine_id,
            timestamp=timestamp,
            health_index=max(0.0, min(100.0, health_index)),
            overall_state=overall_state,
            uncertainty_bounds=uncertainty_bounds,
            subsystem_scores=subsystem_scores,
            active_hypotheses=active_hypotheses,
            degradation_velocity_per_min=round(degradation_velocity_per_min, 3),
            diagnostic_summary=diagnostic_summary,
            recommended_action=recommended_action,
            provenance_reference=provenance_reference,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "engine_id": self.engine_id,
            "timestamp": self.timestamp,
            "health_index": round(self.health_index, 2),
            "overall_state": self.overall_state.value,
            "uncertainty_bounds": {k: round(v, 4) for k, v in self.uncertainty_bounds.items()},
            "subsystem_scores": {k: v.to_dict() for k, v in self.subsystem_scores.items()},
            "active_hypotheses": [h.to_dict() for h in self.active_hypotheses],
            "degradation_velocity_per_min": self.degradation_velocity_per_min,
            "diagnostic_summary": self.diagnostic_summary,
            "recommended_action": self.recommended_action,
            "provenance_reference": self.provenance_reference,
            "created_at": self.created_at,
        }
