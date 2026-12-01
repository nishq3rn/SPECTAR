"""
PROJECT SPECTAR - Measurement Selection and Twin Input Mapping
Prepares validated, quality-filtered telemetry observations for digital-twin state updating.
"""

from typing import Dict, Any, Optional
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.quality.sensor_quality import ChannelQualityReport, QualityStatus


class MeasurementUpdater:
    """Filters degraded channels and prepares payload for digital twin observer."""

    @staticmethod
    def prepare_twin_packet(
        message: TelemetryMessage,
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
    ) -> Dict[str, Any]:
        """
        Extracts validated channels for digital twin consumption.
        Suppresses channels marked as OUT_OF_BOUNDS.
        """
        packet: Dict[str, Any] = {
            "timestamp_s": message.timestamp,
            "engine_id": message.engine_id,
            "source_mode": message.source_mode,
        }

        for ch, val in message.payload.items():
            if quality_reports and ch in quality_reports:
                rep = quality_reports[ch]
                # Suppress non-physical data from corrupting digital twin state
                if rep.status == QualityStatus.OUT_OF_BOUNDS:
                    continue

            packet[ch] = val

        return packet
