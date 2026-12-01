"""
PROJECT SPECTAR - Real-Time Stream Quality Validator
Detects stuck sensors, rate-of-change spikes, range violations, and signal dropouts.
"""

from typing import Dict, Any, List, Optional
from collections import deque
from .sensor_quality import QualityStatus, ChannelQualityReport
from telemetry.ingestion.sensor_mapper import SensorMapper


class StreamValidator:
    """Monitors live telemetry streams for sensor degradation, freeze, and plausibility breaches."""

    def __init__(
        self,
        sensor_mapper: Optional[SensorMapper] = None,
        stuck_window_size: int = 25,
    ):
        self.sensor_mapper = sensor_mapper or SensorMapper()
        self.stuck_window_size = stuck_window_size
        self._history: Dict[str, deque[float]] = {}
        self._last_values: Dict[str, float] = {}
        self._last_timestamps: Dict[str, float] = {}

    def audit_frame(
        self,
        timestamp: float,
        payload: Dict[str, float],
    ) -> Dict[str, ChannelQualityReport]:
        """
        Audits all incoming channel values against quality criteria.
        Returns: Dict mapping channel_name -> ChannelQualityReport
        """
        reports: Dict[str, ChannelQualityReport] = {}

        for ch, val in payload.items():
            report = self._evaluate_channel(ch, val, timestamp)
            reports[ch] = report

            # Update channel history
            if ch not in self._history:
                self._history[ch] = deque(maxlen=self.stuck_window_size)
            self._history[ch].append(val)
            self._last_values[ch] = val
            self._last_timestamps[ch] = timestamp

        return reports

    def _evaluate_channel(self, channel: str, value: float, timestamp: float) -> ChannelQualityReport:
        bounds = self.sensor_mapper.get_plausibility_bounds(channel)

        # 1. Physical range check
        if bounds:
            min_p = bounds.get("min_physical", -1e9)
            max_p = bounds.get("max_physical", 1e9)
            if value < min_p or value > max_p:
                return ChannelQualityReport(
                    channel=channel,
                    status=QualityStatus.OUT_OF_BOUNDS,
                    observed_value=value,
                    confidence_score=0.0,
                    anomaly_reason=f"Value {value} breaches physical limits [{min_p}, {max_p}]",
                )

        # 2. Rate of change (spike) check
        if channel in self._last_values and bounds and "max_rate_of_change" in bounds:
            dt = timestamp - self._last_timestamps.get(channel, timestamp)
            if 0.001 < dt < 1.0:
                delta = abs(value - self._last_values[channel])
                rate = delta / dt
                max_rate = bounds["max_rate_of_change"]
                if rate > max_rate:
                    return ChannelQualityReport(
                        channel=channel,
                        status=QualityStatus.SUSPECT_SPIKE,
                        observed_value=value,
                        confidence_score=0.30,
                        anomaly_reason=f"Rate of change {rate:.1f}/s exceeds maximum {max_rate}/s",
                    )

        # 3. Stuck sensor (freeze) check
        # Dynamic channels like RPM and MAP must show slight sensor noise / movement when engine is active
        if channel in self._history and len(self._history[channel]) == self.stuck_window_size:
            recent_vals = list(self._history[channel])
            # Only check stuck sensor for dynamic channels (not constant throttle or stopped engine)
            if channel in ("engine_speed_rpm", "manifold_pressure_bar") and value > 500.0:
                val_range = max(recent_vals) - min(recent_vals)
                if val_range < 1e-4:
                    return ChannelQualityReport(
                        channel=channel,
                        status=QualityStatus.STUCK_VALUE,
                        observed_value=value,
                        confidence_score=0.20,
                        anomaly_reason=f"Channel frozen at constant {value} over {self.stuck_window_size} frames",
                    )

        return ChannelQualityReport(
            channel=channel,
            status=QualityStatus.HEALTHY,
            observed_value=value,
            confidence_score=1.0,
        )

    def reset(self) -> None:
        """Clears memory buffers."""
        self._history.clear()
        self._last_values.clear()
        self._last_timestamps.clear()
