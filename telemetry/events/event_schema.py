"""
PROJECT SPECTAR - Telemetry Event Schema & Structured Event Taxonomy
Provides standardized event structures for diagnostics, audit trails, and operator alerts.
"""

from enum import Enum
from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional
import time
import uuid


class EventSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventType(str, Enum):
    TELEMETRY_INGESTED = "TELEMETRY_INGESTED"
    TELEMETRY_REJECTED = "TELEMETRY_REJECTED"
    SENSOR_QUALITY_WARNING = "SENSOR_QUALITY_WARNING"
    TIME_REVERSAL_DETECTED = "TIME_REVERSAL_DETECTED"
    DUPLICATE_PACKET_DROPPED = "DUPLICATE_PACKET_DROPPED"
    LARGE_TIME_GAP_CLAMPED = "LARGE_TIME_GAP_CLAMPED"
    RESIDUAL_THRESHOLD_BREACH = "RESIDUAL_THRESHOLD_BREACH"
    TWIN_STATE_UPDATED = "TWIN_STATE_UPDATED"
    TWIN_STATE_INVALID = "TWIN_STATE_INVALID"
    AI_INFERENCE_TRIGGERED = "AI_INFERENCE_TRIGGERED"
    AI_INFERENCE_COMPLETED = "AI_INFERENCE_COMPLETED"
    AI_INFERENCE_FAILED = "AI_INFERENCE_FAILED"
    QUEUE_BACKPRESSURE_ACTIVE = "QUEUE_BACKPRESSURE_ACTIVE"
    REPLAY_STARTED = "REPLAY_STARTED"
    REPLAY_PAUSED = "REPLAY_PAUSED"
    REPLAY_RESUMED = "REPLAY_RESUMED"
    REPLAY_STOPPED = "REPLAY_STOPPED"
    REPLAY_COMPLETED = "REPLAY_COMPLETED"


@dataclass
class TelemetryEvent:
    """Canonical event record capturing operational and diagnostic occurrences."""
    event_id: str
    event_type: str
    severity: str
    timestamp: float
    source_mode: str
    subsystem: str
    message: str
    engine_id: str = "AE330_SN_001"
    channel: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def create(
        cls,
        event_type: EventType,
        severity: EventSeverity,
        subsystem: str,
        message: str,
        source_mode: str = "recorded",
        channel: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        engine_id: str = "AE330_SN_001",
    ) -> "TelemetryEvent":
        return cls(
            event_id=f"EVT_{uuid.uuid4().hex[:12].upper()}",
            event_type=event_type.value if hasattr(event_type, "value") else str(event_type),
            severity=severity.value if hasattr(severity, "value") else str(severity),
            timestamp=round(time.time(), 4),
            source_mode=source_mode,
            subsystem=subsystem,
            message=message,
            engine_id=engine_id,
            channel=channel,
            details=details or {},
        )
