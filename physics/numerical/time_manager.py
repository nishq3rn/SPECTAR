"""
PROJECT SPECTAR - Simulation Time & Telemetry Clock Manager
Guarantees monotonic simulation progression and protects against irregular telemetry arrival.
"""

from typing import Tuple, Dict, Any, Optional


class SimulationTimeManager:
    """Manages digital twin time vector and telemetry interval validation."""

    def __init__(
        self,
        nominal_dt: float = 0.05,
        max_allowable_step: float = 0.50,
        min_allowable_step: float = 0.001,
    ):
        self.nominal_dt = nominal_dt
        self.max_allowable_step = max_allowable_step
        self.min_allowable_step = min_allowable_step
        self.current_time_s: float = 0.0
        self.previous_timestamp: Optional[float] = None
        self.total_step_count: int = 0
        self.gap_count: int = 0
        self.reversal_count: int = 0

    def validate_and_advance(self, incoming_timestamp_s: float) -> Tuple[float, str]:
        """
        Validates incoming telemetry timestamp and computes effective integration interval.
        Returns: (effective_dt, status_flag)
        """
        if self.previous_timestamp is None:
            self.previous_timestamp = incoming_timestamp_s
            self.current_time_s = incoming_timestamp_s
            self.total_step_count += 1
            return (self.nominal_dt, "INITIAL_STEP")

        dt = incoming_timestamp_s - self.previous_timestamp

        # Case 1: Negative or zero dt (Out of order telemetry packet)
        if dt <= 0.0:
            self.reversal_count += 1
            return (0.0, "TIME_REVERSAL_IGNORED")

        # Case 2: Abnormally small dt (< 1 ms)
        if dt < self.min_allowable_step:
            effective_dt = self.min_allowable_step
            status = "SUB_MILLISECOND_STEP"
        # Case 3: Large telemetry gap (> max_allowable_step)
        elif dt > self.max_allowable_step:
            self.gap_count += 1
            # Clamp step to prevent integration divergence
            effective_dt = self.max_allowable_step
            status = "LARGE_TELEMETRY_GAP_CLAMPED"
        else:
            effective_dt = dt
            status = "NOMINAL_STEP"

        self.previous_timestamp = incoming_timestamp_s
        self.current_time_s += effective_dt
        self.total_step_count += 1
        return (effective_dt, status)

    def reset(self, initial_time_s: float = 0.0) -> None:
        """Resets simulation time manager state."""
        self.current_time_s = initial_time_s
        self.previous_timestamp = initial_time_s
        self.total_step_count = 0
        self.gap_count = 0
        self.reversal_count = 0
