"""
PROJECT SPECTAR - Diagnostic Alert Manager
Coordinates active alerts, prevents alert floods, supports operator acknowledgment,
and communicates with the telemetry event pipeline.
"""

from typing import Dict, List, Optional, Any
import logging

from .event_lifecycle import DiagnosticAlert, LifecycleState
from .severity_engine import SeverityEngine, default_severity_engine
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity

logger = logging.getLogger("spectar.diagnostics.alerts")


class AlertManager:
    """Manages active diagnostic alerts, deduplication, and notification routing."""

    def __init__(
        self,
        severity_engine: Optional[SeverityEngine] = None,
        event_manager: Optional[EventManager] = None,
    ):
        self.severity_engine = severity_engine or default_severity_engine
        self.event_manager = event_manager or default_event_manager
        # Map: alert_id -> DiagnosticAlert
        self.alerts: Dict[str, DiagnosticAlert] = {}
        # Map: fault_code -> alert_id (for deduplication)
        self.active_fault_map: Dict[str, str] = {}

    def sync_hypotheses(
        self,
        engine_id: str,
        timestamp: float,
        active_hypotheses: List[FaultHypothesis],
        degradation_velocity_per_min: float = 0.0,
    ) -> List[DiagnosticAlert]:
        """
        Synchronizes active fault hypotheses with open alerts.
        Creates new alerts, updates existing ones, or resolves cleared alerts.
        """
        current_fault_codes = {h.fault_code: h for h in active_hypotheses}
        generated_or_updated: List[DiagnosticAlert] = []

        # 1. Update or create alerts for active hypotheses
        for f_code, hyp in current_fault_codes.items():
            calc_sev = self.severity_engine.determine_severity(hyp, degradation_velocity_per_min)

            if f_code in self.active_fault_map:
                # Existing alert
                aid = self.active_fault_map[f_code]
                alert = self.alerts[aid]
                # Check for severity escalation
                if alert.severity != calc_sev.value:
                    alert.severity = calc_sev.value
                    alert.lifecycle_state = LifecycleState.ESCALATED
                alert.confidence = hyp.confidence
                alert.timestamp = timestamp
                generated_or_updated.append(alert)
            else:
                # New alert
                title = f"{calc_sev.value}: {hyp.fault_name}"
                msg = (
                    f"Fault hypothesis {hyp.fault_name} on {hyp.subsystem.value} "
                    f"escalated to {hyp.state.value} (confidence: {hyp.confidence:.1%})."
                )
                alert = DiagnosticAlert.create(
                    engine_id=engine_id,
                    fault_code=f_code,
                    severity=calc_sev.value,
                    title=title,
                    message=msg,
                    timestamp=timestamp,
                    recommended_action=hyp.recommended_action,
                    confidence=hyp.confidence,
                    details={"hypothesis_id": hyp.hypothesis_id, "state": hyp.state.value},
                )
                self.alerts[alert.alert_id] = alert
                self.active_fault_map[f_code] = alert.alert_id
                generated_or_updated.append(alert)

                # Emit to telemetry event queue
                self._forward_to_event_manager(alert)

        # 2. Resolve alerts whose hypotheses are no longer active
        resolved_codes = [fc for fc in self.active_fault_map if fc not in current_fault_codes]
        for rc in resolved_codes:
            aid = self.active_fault_map[rc]
            alert = self.alerts[aid]
            alert.lifecycle_state = LifecycleState.RESOLVED
            alert.timestamp = timestamp
            del self.active_fault_map[rc]

        return generated_or_updated

    def acknowledge_alert(self, alert_id: str) -> bool:
        if alert_id in self.alerts:
            self.alerts[alert_id].lifecycle_state = LifecycleState.ACKNOWLEDGED
            return True
        return False

    def get_active_alerts(self) -> List[DiagnosticAlert]:
        return [
            a for a in self.alerts.values()
            if a.lifecycle_state in (LifecycleState.RAISED, LifecycleState.ACKNOWLEDGED, LifecycleState.ESCALATED)
        ]

    def _forward_to_event_manager(self, alert: DiagnosticAlert):
        sev_map = {
            "INFO": EventSeverity.INFO,
            "ADVISORY": EventSeverity.INFO,
            "CAUTION": EventSeverity.WARNING,
            "WARNING": EventSeverity.WARNING,
            "CRITICAL": EventSeverity.CRITICAL,
            "EMERGENCY": EventSeverity.CRITICAL,
        }
        ev_sev = sev_map.get(alert.severity, EventSeverity.WARNING)
        self.event_manager.emit(
            event_type=EventType.RESIDUAL_THRESHOLD_BREACH,
            severity=ev_sev,
            source_mode="DIAGNOSTICS",
            subsystem="PROPULSION",
            message=alert.message,
            engine_id=alert.engine_id,
            details={"fault_code": alert.fault_code, "confidence": alert.confidence, "timestamp": alert.timestamp},
        )


default_alert_manager = AlertManager()
