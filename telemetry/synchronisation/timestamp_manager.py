"""
PROJECT SPECTAR - Telemetry Timestamp Manager
Converts ISO/epoch timestamps to UTC, verifies monotonicity, and handles clock drift.
"""

from typing import Tuple, Optional, Union
from datetime import datetime, timezone
import dateutil.parser


class TimestampManager:
    """Manages clock normalization, UTC translation, and interval computation."""

    def __init__(self, max_allowed_gap_s: float = 300.0, max_time_reversal_s: float = 0.050):
        self.max_allowed_gap_s = max_allowed_gap_s
        self.max_time_reversal_s = max_time_reversal_s
        self.previous_timestamp: Optional[float] = None
        self.step_count: int = 0

    @staticmethod
    def parse_to_utc_epoch(raw_ts: Union[int, float, str, datetime]) -> float:
        """Converts arbitrary timestamp representation to epoch float in UTC."""
        if isinstance(raw_ts, (int, float)):
            return float(raw_ts)

        if isinstance(raw_ts, datetime):
            if raw_ts.tzinfo is None:
                # Assume UTC if tzinfo omitted, as documented in SPEC-DOC-105
                raw_ts = raw_ts.replace(tzinfo=timezone.utc)
            return raw_ts.timestamp()

        if isinstance(raw_ts, str):
            try:
                # First attempt numeric float string
                return float(raw_ts)
            except ValueError:
                # Parse ISO-8601 / RFC-3339 string
                dt = dateutil.parser.parse(raw_ts)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.timestamp()

        raise TypeError(f"Cannot parse timestamp of type {type(raw_ts)}")

    def validate_and_calculate_dt(self, current_ts: float) -> Tuple[float, str]:
        """
        Calculates time interval dt relative to previous observation.
        Returns: (effective_dt, status_flag)
        """
        if self.previous_timestamp is None:
            self.previous_timestamp = current_ts
            self.step_count += 1
            return 0.05, "INITIAL_STEP"

        dt = current_ts - self.previous_timestamp

        # Check for backwards time step (out of order or time reversal)
        if dt < -self.max_time_reversal_s:
            return 0.0, "TIME_REVERSAL_REJECTED"
        elif dt < 0.0:
            # Minor sub-50ms jitter: treat as zero step
            effective_dt = 0.001
            status = "JITTER_CLAMPED"
        elif dt > self.max_allowed_gap_s:
            effective_dt = 0.50 # Clamped step for numerical safety
            status = "LARGE_TIME_GAP_CLAMPED"
        else:
            effective_dt = dt
            status = "NOMINAL_STEP"

        self.previous_timestamp = current_ts
        self.step_count += 1
        return effective_dt, status

    def reset(self, initial_ts: Optional[float] = None) -> None:
        """Resets the timestamp tracker."""
        self.previous_timestamp = initial_ts
        self.step_count = 0
