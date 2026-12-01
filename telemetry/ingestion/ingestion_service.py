"""
PROJECT SPECTAR - Telemetry Ingestion Service
Orchestrates parsing, schema validation, unit conversion, sensor mapping, and event recording.
"""

from typing import Dict, Any, Tuple, List, Optional, Union
from dataclasses import dataclass, field
import time

from .message_parser import MessageParser, TelemetryMessage
from .schema_validator import TelemetrySchemaValidator
from .unit_validator import UnitValidator
from .sensor_mapper import SensorMapper
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity


@dataclass
class IngestionResult:
    """Detailed outcome of an ingestion operation."""
    success: bool
    message_id: str
    source_mode: str
    timestamp: float
    canonical_payload: Dict[str, float] = field(default_factory=dict)
    units_applied: Dict[str, str] = field(default_factory=dict)
    conversions_applied: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    normalized_message: Optional[TelemetryMessage] = None

    @property
    def message(self) -> Optional[TelemetryMessage]:
        return self.normalized_message


class IngestionService:
    """Central gateway ingestion engine for Project SPECTAR."""

    def __init__(
        self,
        schema_validator: Optional[TelemetrySchemaValidator] = None,
        sensor_mapper: Optional[SensorMapper] = None,
        event_manager: Optional[EventManager] = None,
    ):
        self.schema_validator = schema_validator or TelemetrySchemaValidator()
        self.sensor_mapper = sensor_mapper or SensorMapper()
        self.event_manager = event_manager or default_event_manager

    def process_raw_dict(self, raw_dict: Dict[str, Any]) -> IngestionResult:
        """Convenience wrapper for dictionary payloads."""
        source_id = raw_dict.get("source_id", "API_INGEST")
        source_mode = raw_dict.get("source_mode", "live")
        return self.ingest(raw_payload=raw_dict, source_id=source_id, source_mode=source_mode)

    def ingest(
        self,
        raw_payload: Union[str, bytes, Dict[str, Any]],
        source_id: str = "INGEST_SERVICE",
        source_mode: str = "recorded",
    ) -> IngestionResult:
        """
        Executes end-to-end ingestion pipeline:
        1. Parsing
        2. Schema validation
        3. Sensor alias resolution
        4. Explicit unit conversion
        5. Quality audit & normalization
        """
        # Step 1: Unpack raw payload
        try:
            msg = MessageParser.parse(raw_payload, default_source_id=source_id, default_source_mode=source_mode)
        except Exception as e:
            err_msg = f"Message parsing error: {e}"
            self.event_manager.emit(
                event_type=EventType.TELEMETRY_REJECTED,
                severity=EventSeverity.ERROR,
                subsystem="INGESTION",
                message=err_msg,
                source_mode=source_mode,
            )
            return IngestionResult(
                success=False,
                message_id="PARSE_FAILED",
                source_mode=source_mode,
                timestamp=time.time(),
                errors=[err_msg],
            )

        # Step 2: Schema validation
        is_valid_schema, schema_errors = self.schema_validator.validate_message(msg.to_dict())
        if not is_valid_schema:
            err_msg = f"Schema validation failed for {msg.message_id}: {'; '.join(schema_errors)}"
            self.event_manager.emit(
                event_type=EventType.TELEMETRY_REJECTED,
                severity=EventSeverity.WARNING,
                subsystem="INGESTION",
                message=err_msg,
                source_mode=msg.source_mode,
                details={"errors": schema_errors},
            )
            return IngestionResult(
                success=False,
                message_id=msg.message_id,
                source_mode=msg.source_mode,
                timestamp=msg.timestamp,
                errors=schema_errors,
            )

        # Step 3 & 4: Sensor alias mapping and unit normalization
        canonical_payload: Dict[str, float] = {}
        units_applied: Dict[str, str] = {}
        conversions_applied: List[str] = []

        for raw_chan, raw_val in msg.payload.items():
            canon_name = self.sensor_mapper.resolve_channel(raw_chan)
            declared_unit = msg.units.get(raw_chan, msg.units.get(canon_name))

            std_val, std_unit, was_converted = UnitValidator.convert_to_canonical(
                channel=canon_name,
                value=raw_val,
                unit=declared_unit,
            )
            canonical_payload[canon_name] = std_val
            units_applied[canon_name] = std_unit
            if was_converted:
                conversions_applied.append(f"{raw_chan} ({declared_unit}) -> {canon_name} ({std_unit})")

        # Step 5: Update message with normalized payload and provenance
        msg.payload = canonical_payload
        msg.units = units_applied
        msg.provenance_metadata["conversions"] = conversions_applied
        msg.provenance_metadata["raw_channel_count"] = len(msg.raw_payload)
        msg.provenance_metadata["canonical_channel_count"] = len(canonical_payload)

        # Emit successful ingestion event
        self.event_manager.emit(
            event_type=EventType.TELEMETRY_INGESTED,
            severity=EventSeverity.INFO,
            subsystem="INGESTION",
            message=f"Telemetry packet {msg.message_id} successfully normalized ({len(canonical_payload)} channels).",
            source_mode=msg.source_mode,
            details={"message_id": msg.message_id, "channels": list(canonical_payload.keys())},
        )

        return IngestionResult(
            success=True,
            message_id=msg.message_id,
            source_mode=msg.source_mode,
            timestamp=msg.timestamp,
            canonical_payload=canonical_payload,
            units_applied=units_applied,
            conversions_applied=conversions_applied,
            errors=[],
            normalized_message=msg,
        )
