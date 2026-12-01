"""
PROJECT SPECTAR - Sensor Quality Classifications & Quality Status Enum
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any, Optional


class QualityStatus(str, Enum):
    HEALTHY = "HEALTHY"
    SUSPECT_SPIKE = "SUSPECT_SPIKE"
    STUCK_VALUE = "STUCK_VALUE"
    OUT_OF_BOUNDS = "OUT_OF_BOUNDS"
    EXCESSIVE_NOISE = "EXCESSIVE_NOISE"
    MISSING = "MISSING"


@dataclass
class ChannelQualityReport:
    """Quality diagnostic for an individual telemetry sensor channel."""
    channel: str
    status: QualityStatus
    observed_value: Optional[float]
    confidence_score: float = 1.0  # 0.0 (unusable) to 1.0 (nominal)
    anomaly_reason: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "channel": self.channel,
            "status": self.status.value,
            "observed_value": self.observed_value,
            "confidence_score": self.confidence_score,
            "anomaly_reason": self.anomaly_reason,
        }
