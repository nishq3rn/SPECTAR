"""
PROJECT SPECTAR - Residual Processor & Threshold Audit
Audits innovation residuals against EASA warning thresholds and emits diagnostic alerts.
"""

from typing import Dict, Any, List, Optional
from physics.engine.engine_state import EngineOutputs
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity, TelemetryEvent


class ResidualProcessor:
    """Monitors observer residual innovations and triggers advisory threshold alerts."""

    def __init__(self, event_manager: Optional[EventManager] = None):
        self.event_manager = event_manager or default_event_manager

    def evaluate_residuals(
        self,
        outputs: EngineOutputs,
        engine_id: str = "AE330_SN_001",
        source_mode: str = "recorded",
    ) -> List[TelemetryEvent]:
        """Scans Z-residuals and emits events for anomalies exceeding 3-sigma."""
        events: List[TelemetryEvent] = []

        for ch, z in outputs.normalized_z_residuals.items():
            if abs(z) >= 3.0:
                raw_r = outputs.residuals.get(ch, 0.0)
                msg = f"Innovation residual breach on '{ch}': delta={raw_r:+.2f} (Z={z:+.1f})"
                evt = self.event_manager.emit(
                    event_type=EventType.RESIDUAL_THRESHOLD_BREACH,
                    severity=EventSeverity.WARNING,
                    subsystem="TWIN_OBSERVER",
                    message=msg,
                    source_mode=source_mode,
                    channel=ch,
                    details={
                        "residual": raw_r,
                        "z_score": z,
                        "health_index": outputs.health_index,
                        "advisory": outputs.diagnostic_advisory,
                    },
                    engine_id=engine_id,
                )
                events.append(evt)

        return events
