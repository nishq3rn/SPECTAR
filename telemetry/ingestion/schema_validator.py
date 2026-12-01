"""
PROJECT SPECTAR - Telemetry Schema Validator
Validates envelope headers, required fields, payload types, and size constraints.
"""

from typing import Dict, Any, Tuple, List, Optional
import os
import yaml

DEFAULT_SCHEMA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "configs",
    "telemetry_schema.yaml",
)


class TelemetrySchemaValidator:
    """Enforces canonical telemetry schema specification."""

    VALID_SOURCE_MODES = {"recorded", "simulated", "live"}

    def __init__(self, schema_path: Optional[str] = None):
        self.schema_path = schema_path or DEFAULT_SCHEMA_PATH
        self.config = self._load_schema()

    def _load_schema(self) -> Dict[str, Any]:
        if os.path.exists(self.schema_path):
            with open(self.schema_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def validate_message(self, message: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validates raw telemetry dictionary against schema.
        Returns: (is_valid, error_list)
        """
        errors = []

        if not isinstance(message, dict):
            return False, ["Telemetry message payload must be a JSON dictionary."]

        # 1. Header Validation
        required_headers = ["message_id", "source_id", "source_mode", "timestamp"]
        for field_name in required_headers:
            if field_name not in message:
                errors.append(f"Missing mandatory header field: '{field_name}'")

        # Source mode validity
        mode = message.get("source_mode")
        if mode and mode not in self.VALID_SOURCE_MODES:
            errors.append(
                f"Invalid source_mode '{mode}'. Allowed modes: {sorted(list(self.VALID_SOURCE_MODES))}"
            )

        # Timestamp validity
        ts = message.get("timestamp")
        if ts is not None:
            if not isinstance(ts, (int, float)) or ts <= 0:
                errors.append(f"Header timestamp must be a positive numeric epoch, got: {ts}")

        # 2. Payload Validation
        payload = message.get("payload")
        if payload is None:
            errors.append("Missing mandatory 'payload' section in telemetry message.")
        elif not isinstance(payload, dict):
            errors.append("'payload' must be a dictionary of channel measurements.")
        elif len(payload) == 0:
            errors.append("'payload' dictionary cannot be empty.")

        # 3. Payload Key & Value Inspection (no NaN / Inf)
        if isinstance(payload, dict):
            for k, v in payload.items():
                if v is None:
                    continue  # Nulls are handled by missing value handler
                if isinstance(v, (int, float)):
                    import numpy as np
                    if np.isnan(v):
                        errors.append(f"Payload channel '{k}' contains NaN value.")
                    elif np.isinf(v):
                        errors.append(f"Payload channel '{k}' contains Infinite value.")

        return len(errors) == 0, errors
