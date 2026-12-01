"""
PROJECT SPECTAR - Universal Anomaly Scoring & Severity Categorization
Maps heterogeneous detector scores to standard [0, 100] scale and operational severity tiers.
"""

from typing import Dict, List, Optional
import numpy as np


class AnomalyScorer:
    """Standardizes anomaly scores and assigns aviation severity bands."""

    SEVERITY_NOMINAL = "NOMINAL"
    SEVERITY_SLIGHT_DEVIATION = "SLIGHT_DEVIATION"
    SEVERITY_WARNING = "WARNING"
    SEVERITY_CRITICAL = "CRITICAL"

    @classmethod
    def get_severity_tier(cls, score: float) -> str:
        """Classifies continuous anomaly score into operational alert tier."""
        if score < 35.0:
            return cls.SEVERITY_NOMINAL
        elif score < 50.0:
            return cls.SEVERITY_SLIGHT_DEVIATION
        elif score < 75.0:
            return cls.SEVERITY_WARNING
        else:
            return cls.SEVERITY_CRITICAL

    @classmethod
    def normalize_scores(cls, raw_scores: np.ndarray, reference_threshold: float) -> np.ndarray:
        """Normalizes raw scores such that reference_threshold maps to 50.0."""
        denom = max(reference_threshold, 1e-6)
        scaled = (raw_scores / denom) * 50.0
        return np.clip(scaled, 0.0, 100.0)
