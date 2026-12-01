"""
PROJECT SPECTAR - Engine-Health-to-Mission Impact Subsystem
"""

from .health_impact_registry import (
    MissionImpactType,
    HealthImpactDefinition,
    HealthImpactRegistry,
    default_health_impact_registry,
)
from .impact_mapper import (
    SegmentImpactResult,
    HealthImpactMapper,
    default_impact_mapper,
)

__all__ = [
    "MissionImpactType",
    "HealthImpactDefinition",
    "HealthImpactRegistry",
    "default_health_impact_registry",
    "SegmentImpactResult",
    "HealthImpactMapper",
    "default_impact_mapper",
]
