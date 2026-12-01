"""
PROJECT SPECTAR - Flight Phase & Operational Event Correlation
Distinguishes benign operational transients (takeoff throttle bursts, rapid descents)
from true uncommanded mechanical or thermal degradation.
"""

from typing import Dict, Any, Optional
from enum import Enum


class FlightRegime(str, Enum):
    GROUND_IDLE = "GROUND_IDLE"
    TAKEOFF_CLIMB = "TAKEOFF_CLIMB"
    CRUISE = "CRUISE"
    DESCENT = "DESCENT"
    TRANSIENT = "TRANSIENT"


class EventCorrelator:
    """Infers flight regime and determines if transients suppress steady-state rules."""

    def __init__(self):
        self.last_throttle_time: float = 0.0
        self.last_rpm: float = 0.0

    def infer_regime(
        self,
        engine_speed_rpm: float,
        manifold_pressure_bar: float,
        timestamp: float,
    ) -> FlightRegime:
        rpm_delta = abs(engine_speed_rpm - self.last_rpm)
        self.last_rpm = engine_speed_rpm

        # Detect sharp transient
        if rpm_delta > 250.0:
            self.last_throttle_time = timestamp
            return FlightRegime.TRANSIENT

        if timestamp - self.last_throttle_time < 3.0:
            return FlightRegime.TRANSIENT

        if engine_speed_rpm < 1100.0:
            return FlightRegime.GROUND_IDLE
        elif engine_speed_rpm > 3500.0 or manifold_pressure_bar > 2.2:
            return FlightRegime.TAKEOFF_CLIMB
        elif 1800.0 <= engine_speed_rpm <= 3500.0:
            return FlightRegime.CRUISE
        else:
            return FlightRegime.DESCENT

    def should_suppress_thermal_alarm(self, regime: FlightRegime) -> bool:
        """Thermal stabilization requires steady-state cruise or prolonged climb; suppress during sharp throttle transients."""
        return regime == FlightRegime.TRANSIENT


default_event_correlator = EventCorrelator()
