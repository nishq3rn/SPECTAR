"""
PROJECT SPECTAR - Telemetry Message Parser & Container Dataclasses
Unpacks heterogeneous transport payloads into strongly-typed telemetry containers.
"""

from dataclasses import dataclass, field, asdict
from typing import Dict, Any, Optional, Union
import json
import time
import uuid


@dataclass
class TelemetryMessage:
    """Strongly-typed canonical telemetry message container."""
    message_id: str
    source_id: str
    source_mode: str
    timestamp: float
    payload: Dict[str, float]
    engine_id: str = "AE330_SN_001"
    recording_id: Optional[str] = None
    sequence_number: Optional[int] = None
    ingestion_timestamp: float = field(default_factory=lambda: round(time.time(), 4))
    units: Dict[str, str] = field(default_factory=dict)
    raw_payload: Dict[str, Any] = field(default_factory=dict)
    provenance_metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TelemetryMessage":
        payload = data.get("payload", {})
        # Filter numeric values for payload
        clean_payload = {
            k: float(v) for k, v in payload.items() if isinstance(v, (int, float))
        }
        return cls(
            message_id=str(data.get("message_id", f"MSG_{uuid.uuid4().hex[:12].upper()}")),
            source_id=str(data.get("source_id", "UNKNOWN_SOURCE")),
            source_mode=str(data.get("source_mode", "recorded")),
            timestamp=float(data.get("timestamp", time.time())),
            payload=clean_payload,
            engine_id=str(data.get("engine_id", "AE330_SN_001")),
            recording_id=data.get("recording_id"),
            sequence_number=data.get("sequence_number"),
            ingestion_timestamp=float(data.get("ingestion_timestamp", time.time())),
            units=data.get("units", {}),
            raw_payload=payload,
            provenance_metadata=data.get("provenance_metadata", {}),
        )


class MessageParser:
    """Unpacks JSON, dictionaries, or tabular row representations into TelemetryMessage."""

    @staticmethod
    def parse(
        raw_input: Union[str, bytes, Dict[str, Any]],
        default_source_id: str = "GATEWAY_INGEST",
        default_source_mode: str = "recorded",
    ) -> TelemetryMessage:
        """Parses arbitrary payload into validated TelemetryMessage."""
        if isinstance(raw_input, (str, bytes)):
            try:
                data = json.loads(raw_input)
            except Exception as e:
                raise ValueError(f"Failed to parse JSON telemetry payload: {e}")
        elif isinstance(raw_input, dict):
            data = raw_input
        else:
            raise TypeError(f"Unsupported telemetry payload type: {type(raw_input)}")

        # Check if flat packet (channels at root) or enveloped packet (with header/payload)
        if "payload" in data and isinstance(data["payload"], dict):
            # Enveloped message
            msg = TelemetryMessage.from_dict(data)
        else:
            # Flat dictionary representation
            ts = float(data.get("timestamp_s", data.get("timestamp", data.get("Time", time.time()))))
            msg_id = str(data.get("message_id", f"MSG_{uuid.uuid4().hex[:12].upper()}"))
            source_id = str(data.get("source_id", default_source_id))
            source_mode = str(data.get("source_mode", default_source_mode))
            engine_id = str(data.get("engine_id", "AE330_SN_001"))

            # Extract numeric channels
            channels = {}
            for k, v in data.items():
                if k in ("message_id", "source_id", "source_mode", "timestamp", "timestamp_s", "engine_id", "Time"):
                    continue
                if isinstance(v, (int, float)):
                    channels[k] = float(v)

            msg = TelemetryMessage(
                message_id=msg_id,
                source_id=source_id,
                source_mode=source_mode,
                timestamp=round(ts, 4),
                payload=channels,
                engine_id=engine_id,
                raw_payload=data,
            )

        return msg
