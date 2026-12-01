"""
PROJECT SPECTAR - Quality Event Generator
Translates sensor quality anomalies into structured diagnostic events.
"""

from typing import Dict, List, Optional
from .sensor_quality import ChannelQualityReport, QualityStatus
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity, TelemetryEvent


class QualityEventDispatcher:
    """Dispatches quality warning events when sensor telemetry shows degradation."""

    def __init__(self, event_manager: Optional[EventManager] = None):
        self.event_manager = event_manager or default_event_manager

    def process_quality_reports(
        self,
        reports: Dict[str, ChannelQualityReport],
        source_mode: str = "recorded",
        engine_id: str = "AE330_SN_001",
    ) -> List[TelemetryEvent]:
        """Scans reports and emits events for anomalous channels."""
        emitted_events: List[TelemetryEvent] = []

        for ch, rep in reports.items():
            if rep.status != QualityStatus.HEALTHY:
                severity = (
                    EventSeverity.ERROR if rep.status == QualityStatus.OUT_OF_BOUNDS
                    else EventSeverity.WARNING
                )
                msg = f"Sensor quality anomaly on '{ch}': {rep.status.value} ({rep.anomaly_reason})"

                evt = self.event_manager.emit(
                    event_type=EventType.SENSOR_QUALITY_WARNING,
                    severity=severity,
                    subsystem="QUALITY_MONITOR",
                    message=msg,
                    source_mode=source_mode,
                    channel=ch,
                    details=rep.to_dict(),
                    engine_id=engine_id,
                )
                emitted_events.append(evt)

        return emitted_events
