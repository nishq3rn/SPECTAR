"""
PROJECT SPECTAR - Multi-Rate Sensor Channel Aligner
Synchronizes asynchronous multi-frequency channels into coherent digital-twin input frames.
"""

from typing import Dict, Any, Optional, Set, List
from dataclasses import dataclass, field


@dataclass
class AlignedFrame:
    """Coherent multi-channel snapshot aligned to a master timestamp."""
    timestamp: float
    channels: Dict[str, float]
    derived_channels: Set[str] = field(default_factory=set)
    missing_channels: Set[str] = field(default_factory=set)
    is_complete: bool = True


class MultiRateAligner:
    """Maintains last-known state and forward-fills compatible slow channels with strict hold bounds."""

    # Maximum permitted hold horizons before declaring a channel stale
    DEFAULT_HOLD_LIMITS_S: Dict[str, float] = {
        "engine_speed_rpm": 0.20,             # 20 Hz dynamic
        "manifold_pressure_bar": 0.25,        # 10 Hz dynamic
        "throttle_pct": 0.30,                 # 10 Hz control
        "fuel_flow_lph": 0.50,                # 5 Hz
        "oil_pressure_bar": 0.50,             # 5 Hz
        "exhaust_gas_temperature_c": 1.0,     # 5 Hz thermal
        "cylinder_head_temperature_c": 2.5,   # 1 Hz thermal
        "coolant_temperature_c": 3.0,         # 1 Hz thermal
        "oil_temperature_c": 3.0,             # 1 Hz thermal
        "ambient_pressure_bar": 5.0,          # 1 Hz atmospheric
        "ambient_temperature_c": 5.0,         # 1 Hz atmospheric
        "indicated_airspeed_mps": 1.0,        # 5 Hz flight
    }

    def __init__(self, hold_limits: Optional[Dict[str, float]] = None):
        self.hold_limits = hold_limits or self.DEFAULT_HOLD_LIMITS_S
        self._last_values: Dict[str, float] = {}
        self._last_timestamps: Dict[str, float] = {}

    def align(self, timestamp: float, current_payload: Dict[str, float], required_channels: Optional[List[str]] = None) -> AlignedFrame:
        """
        Combines current observation with fresh held states.
        """
        aligned_channels: Dict[str, float] = {}
        derived_channels: Set[str] = set()
        missing_channels: Set[str] = set()

        # Update last observed values with current packet
        for k, v in current_payload.items():
            self._last_values[k] = v
            self._last_timestamps[k] = timestamp

        # Determine target channels to assemble
        target_keys = required_channels or list(self.DEFAULT_HOLD_LIMITS_S.keys())

        for ch in target_keys:
            if ch in current_payload:
                # Direct sensor observation
                aligned_channels[ch] = current_payload[ch]
            elif ch in self._last_values:
                # Check hold expiration
                last_t = self._last_timestamps[ch]
                max_hold = self.hold_limits.get(ch, 1.0)
                if (timestamp - last_t) <= max_hold:
                    # Valid forward-fill within physical time limit
                    aligned_channels[ch] = self._last_values[ch]
                    derived_channels.add(ch)
                else:
                    missing_channels.add(ch)
            else:
                missing_channels.add(ch)

        is_complete = len(missing_channels) == 0

        return AlignedFrame(
            timestamp=timestamp,
            channels=aligned_channels,
            derived_channels=derived_channels,
            missing_channels=missing_channels,
            is_complete=is_complete,
        )

    def reset(self) -> None:
        """Clears memory buffers."""
        self._last_values.clear()
        self._last_timestamps.clear()
