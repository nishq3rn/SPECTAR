"""
PROJECT SPECTAR - Observation and Parameter Validator
Validates schema, data types, and completeness of telemetry and parameter dictionaries.
"""

from typing import Dict, List, Tuple, Any, Optional
import numpy as np


class ParameterValidator:
    """Validates structural and numeric integrity of telemetry dictionaries."""

    REQUIRED_TELEMETRY_KEYS = [
        "engine_speed_rpm",
        "throttle_pct",
    ]

    @classmethod
    def validate_telemetry_packet(cls, telemetry: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validates presence and numeric soundness of telemetry packet.
        Returns: (is_valid, list_of_error_messages)
        """
        errors = []
        if not isinstance(telemetry, dict):
            return False, ["Telemetry packet must be a dictionary."]

        # Check required fields
        for req in cls.REQUIRED_TELEMETRY_KEYS:
            if req not in telemetry:
                # Check for common alias (e.g. rpm vs engine_speed_rpm)
                if req == "engine_speed_rpm" and ("rpm" in telemetry or "engine_rpm" in telemetry):
                    continue
                if req == "throttle_pct" and ("throttle" in telemetry or "power_pct" in telemetry):
                    continue
                errors.append(f"Missing mandatory telemetry channel: '{req}'")

        # Check numeric validity (no NaNs, Infinities)
        for k, v in telemetry.items():
            if isinstance(v, (int, float)):
                if np.isnan(v):
                    errors.append(f"Channel '{k}' contains NaN value.")
                elif np.isinf(v):
                    errors.append(f"Channel '{k}' contains Infinite value.")

        return len(errors) == 0, errors
