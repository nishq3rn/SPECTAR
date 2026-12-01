"""
PROJECT SPECTAR - Feature Engineering Configuration & Definitions
Defines feature categories, window configurations, and strongly-typed metadata schemas.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict, Any


class FeatureCategory(str, Enum):
    """Classification of engineering features."""
    STATISTICAL = "STATISTICAL"
    TEMPORAL = "TEMPORAL"
    THERMAL = "THERMAL"
    MECHANICAL = "MECHANICAL"
    PRESSURE = "PRESSURE"
    FUEL = "FUEL"
    OPERATING_CONDITION = "OPERATING_CONDITION"
    CROSS_SENSOR = "CROSS_SENSOR"
    SIGNAL_DOMAIN = "SIGNAL_DOMAIN"
    REFERENCE_MODEL = "REFERENCE_MODEL"


@dataclass
class WindowConfig:
    """Window configuration for rolling and historical statistical calculations."""
    window_size: int = 10  # Sample count window
    time_duration_sec: Optional[float] = 10.0  # Equivalent physical time
    min_periods: int = 1  # Minimum non-null samples required
    window_type: str = "CAUSAL_ROLLING"  # Strictly backward-looking
    decay_alpha: Optional[float] = None  # For exponential smoothing (EMA)


@dataclass
class FeatureDefinition:
    """Complete engineering specification and metadata for a single feature."""
    feature_id: str
    feature_name: str
    category: FeatureCategory
    description: str
    input_channels: List[str]
    semantic_inputs: List[str]
    mathematical_formula: str
    physical_interpretation: str
    output_unit: str
    window: Optional[WindowConfig] = None
    is_causal: bool = True
    is_realtime_compatible: bool = True
    requires_reference_model: bool = False
    applicable_domains: List[str] = field(default_factory=lambda: ["ALL"])
    computational_complexity: str = "O(1)"
    notes: Optional[str] = None
