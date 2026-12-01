"""
PROJECT SPECTAR - Diagnostic Event Lifecycle
State machine for tracking diagnostic events from generation to resolution.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum
import time
import uuid


class LifecycleState(str, Enum):
    RAISED = "RAISED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    SUPPRESSED = "SUPPRESSED"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"


@dataclass
class DiagnosticAlert:
    """Actionable diagnostic notification with tracked lifecycle."""
    alert_id: str
    engine_id: str
    fault_code: str
    severity: str
    title: str
    message: str
    lifecycle_state: LifecycleState
    timestamp: float
    recommended_action: str
    confidence: float
    details: Dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    @classmethod
    def create(
        cls,
        engine_id: str,
        fault_code: str,
        severity: str,
        title: str,
        message: str,
        timestamp: float,
        recommended_action: str,
        confidence: float,
        details: Optional[Dict[str, Any]] = None,
        alert_id: Optional[str] = None,
    ) -> "DiagnosticAlert":
        aid = alert_id or f"ALT_{fault_code}_{uuid.uuid4().hex[:8].upper()}"
        return cls(
            alert_id=aid,
            engine_id=engine_id,
            fault_code=fault_code,
            severity=severity,
            title=title,
            message=message,
            lifecycle_state=LifecycleState.RAISED,
            timestamp=timestamp,
            recommended_action=recommended_action,
            confidence=confidence,
            details=details or {},
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "engine_id": self.engine_id,
            "fault_code": self.fault_code,
            "severity": self.severity,
            "title": self.title,
            "message": self.message,
            "lifecycle_state": self.lifecycle_state.value,
            "timestamp": self.timestamp,
            "recommended_action": self.recommended_action,
            "confidence": round(self.confidence, 4),
            "details": self.details,
            "created_at": self.created_at,
        }
