"""
PROJECT SPECTAR - Mission Risk Contributor Model
Structured representations of factors contributing to flight operational risk.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import uuid


@dataclass
class MissionRiskContributor:
    """Individual identifiable contributor to mission risk."""
    contributor_id: str
    title: str
    description: str
    related_subsystem: str
    evidence_source: str
    persistence_seconds: float
    affected_segments: List[str]
    potential_mission_relevance: str
    uncertainty_level: str       # LOW, MEDIUM, HIGH
    assessment_limitations: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "contributor_id": self.contributor_id,
            "title": self.title,
            "description": self.description,
            "related_subsystem": self.related_subsystem,
            "evidence_source": self.evidence_source,
            "persistence_seconds": round(self.persistence_seconds, 1),
            "affected_segments": self.affected_segments,
            "potential_mission_relevance": self.potential_mission_relevance,
            "uncertainty_level": self.uncertainty_level,
            "assessment_limitations": self.assessment_limitations,
        }

    @classmethod
    def create(
        cls,
        title: str,
        description: str,
        related_subsystem: str,
        evidence_source: str,
        persistence_seconds: float,
        affected_segments: List[str],
        potential_mission_relevance: str,
        uncertainty_level: str = "LOW",
        assessment_limitations: str = "",
        contributor_id: Optional[str] = None,
    ) -> "MissionRiskContributor":
        cid = contributor_id or f"RC_{uuid.uuid4().hex[:8].upper()}"
        return cls(
            contributor_id=cid,
            title=title,
            description=description,
            related_subsystem=related_subsystem,
            evidence_source=evidence_source,
            persistence_seconds=persistence_seconds,
            affected_segments=affected_segments,
            potential_mission_relevance=potential_mission_relevance,
            uncertainty_level=uncertainty_level,
            assessment_limitations=assessment_limitations,
        )
