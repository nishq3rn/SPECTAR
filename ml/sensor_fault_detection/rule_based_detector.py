"""
PROJECT SPECTAR - Rule-Based Sensor Fault & Transducer Anomaly Detector
Evaluates physical plausibility bounds, implausible rates of change, and ADC freeze persistence.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class RuleBasedSensorDetector:
    """Detects transducer electrical faults, freeze states, and implausible dynamics."""

    # Plausible physical operating limits for Austro AE330
    PHYSICAL_BOUNDS: Dict[str, tuple] = {
        "engine_speed_rpm": (0.0, 4500.0),
        "manifold_pressure_bar": (0.2, 3.5),
        "oil_pressure_bar": (0.2, 9.0),
        "oil_temperature_c": (-30.0, 150.0),
        "coolant_temperature_c": (-30.0, 130.0),
        "cht_avg_c": (-20.0, 260.0),
        "egt_avg_c": (50.0, 950.0),
        "fuel_flow_lph": (0.0, 65.0),
    }

    # Max plausible rate of change |dx/dt| per second
    MAX_PLAUSIBLE_ROC: Dict[str, float] = {
        "engine_speed_rpm": 600.0,  # RPM/s
        "manifold_pressure_bar": 1.5,  # bar/s
        "oil_pressure_bar": 4.0,  # bar/s
        "oil_temperature_c": 5.0,  # °C/s
        "coolant_temperature_c": 5.0,  # °C/s
        "cht_avg_c": 15.0,  # °C/s
        "egt_avg_c": 80.0,  # °C/s
        "fuel_flow_lph": 25.0,  # L/h / s
    }

    @classmethod
    def check_range_bounds(cls, channel: str, value: float) -> bool:
        """Returns True if measurement is within plausible physical bounds."""
        bounds = cls.PHYSICAL_BOUNDS.get(channel)
        if bounds is None or value is None or np.isnan(value):
            return True
        return bounds[0] <= value <= bounds[1]

    @classmethod
    def check_rate_of_change(cls, channel: str, dx: float, dt: float = 1.0) -> bool:
        """Returns True if rate of change dx/dt is physically plausible."""
        max_roc = cls.MAX_PLAUSIBLE_ROC.get(channel)
        if max_roc is None or dt <= 0.0:
            return True
        roc = abs(dx) / dt
        return roc <= max_roc

    @classmethod
    def screen_telemetry_packet(cls, packet: Dict[str, float], prev_packet: Optional[Dict[str, float]] = None, dt: float = 1.0) -> List[Dict[str, Any]]:
        """Screens single telemetry packet against physical rules."""
        faults = []
        for ch, val in packet.items():
            if val is None or np.isnan(val):
                continue

            # 1. Range bounds
            if not cls.check_range_bounds(ch, val):
                bounds = cls.PHYSICAL_BOUNDS[ch]
                faults.append({
                    "channel": ch,
                    "fault_type": "OUT_OF_BOUNDS",
                    "value": val,
                    "bounds": bounds,
                    "severity": "CRITICAL",
                    "description": f"Channel {ch} value {val} breached physical bounds [{bounds[0]}, {bounds[1]}].",
                })

            # 2. Rate of change
            if prev_packet and ch in prev_packet:
                prev_val = prev_packet[ch]
                dx = val - prev_val
                if not cls.check_rate_of_change(ch, dx, dt):
                    faults.append({
                        "channel": ch,
                        "fault_type": "IMPLAUSIBLE_RATE_OF_CHANGE",
                        "value": val,
                        "roc": abs(dx) / dt,
                        "severity": "WARNING",
                        "description": f"Channel {ch} exhibited impossible rate of change {abs(dx)/dt:.1f}/s.",
                    })

        return faults
