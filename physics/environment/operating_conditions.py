"""
PROJECT SPECTAR - Flight Regime and Operational State Classifier
Determines flight regimes and aerodynamic cooling conditions.
"""

from enum import Enum
from typing import Dict, Any


class FlightRegime(str, Enum):
    IDLE = "IDLE"
    TAKEOFF = "TAKEOFF"
    CLIMB = "CLIMB"
    CRUISE = "CRUISE"
    LOITER = "LOITER"
    DESCENT = "DESCENT"
    UNKNOWN = "UNKNOWN"


class OperatingConditionClassifier:
    """Classifies aero-piston operating state from telemetry inputs."""

    @staticmethod
    def classify_regime(
        throttle_pct: float,
        rpm: float,
        altitude_rate_mps: float = 0.0,
        airspeed_mps: float = 0.0,
    ) -> FlightRegime:
        """Classifies discrete flight regime based on power demand and flight dynamics."""
        if rpm < 1100.0 or throttle_pct < 10.0:
            return FlightRegime.IDLE
        elif throttle_pct >= 90.0 and rpm >= 3700.0:
            return FlightRegime.TAKEOFF
        elif throttle_pct >= 75.0 and altitude_rate_mps > 1.5:
            return FlightRegime.CLIMB
        elif altitude_rate_mps < -1.5 and throttle_pct <= 45.0:
            return FlightRegime.DESCENT
        elif 40.0 <= throttle_pct <= 60.0 and airspeed_mps < 45.0:
            return FlightRegime.LOITER
        elif 50.0 <= throttle_pct <= 80.0:
            return FlightRegime.CRUISE
        return FlightRegime.CRUISE

    @staticmethod
    def calculate_ram_air_cooling(airspeed_mps: float, air_density_kg_m3: float) -> float:
        """
        Calculates dynamic pressure q = 0.5 * rho * v^2 and cooling air mass flow factor.
        Returns normalized cooling air factor in [1.0, 3.5].
        """
        v_clamped = max(0.0, min(120.0, airspeed_mps))
        dyn_press = 0.5 * air_density_kg_m3 * (v_clamped ** 2)
        # Normalized cooling air flow enhancement over static ground idle
        factor = 1.0 + (dyn_press / 500.0)
        return min(3.5, factor)
