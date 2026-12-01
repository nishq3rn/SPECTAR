"""
PROJECT SPECTAR - Engine Performance Margin Subsystem
"""

from .power_margin import (
    PowerMarginResult,
    PowerMarginCalculator,
    default_power_margin_calculator,
)
from .performance_estimator import (
    EnginePerformanceEstimator,
    default_performance_estimator,
)

__all__ = [
    "PowerMarginResult",
    "PowerMarginCalculator",
    "default_power_margin_calculator",
    "EnginePerformanceEstimator",
    "default_performance_estimator",
]
