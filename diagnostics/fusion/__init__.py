"""
PROJECT SPECTAR - Decision Fusion Subsystem
"""

from .correlation_management import CorrelationManager, default_correlation_manager
from .fusion_strategies import (
    FusionStrategyBase,
    DempsterShaferStrategy,
    WeightedBayesianStrategy,
    ConsensusHybridStrategy,
)
from .fusion_engine import (
    FusionResult,
    DecisionFusionEngine,
    default_fusion_engine,
)

__all__ = [
    "CorrelationManager",
    "default_correlation_manager",
    "FusionStrategyBase",
    "DempsterShaferStrategy",
    "WeightedBayesianStrategy",
    "ConsensusHybridStrategy",
    "FusionResult",
    "DecisionFusionEngine",
    "default_fusion_engine",
]
