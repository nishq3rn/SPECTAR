"""
PROJECT SPECTAR - Real-Time Streaming Feature Computation Engine
Stateful ring-buffered feature extractor for online UAV telemetry processing and digital twin integration.
"""

from collections import deque
from typing import Dict, List, Optional, Any
import numpy as np


class RealTimeFeatureBuffer:
    """
    Maintains fixed-capacity circular ring buffers for continuous streaming telemetry.
    Computes causal statistics and physical features incrementally with O(1) to O(W) complexity.
    """

    def __init__(self, max_window_size: int = 30):
        self.max_window_size = max_window_size
        self._buffers: Dict[str, deque] = {}
        self._last_time_sec: Optional[float] = None
        self._step_counter: int = 0

    def reset(self) -> None:
        """Resets all streaming buffers."""
        self._buffers.clear()
        self._last_time_sec = None
        self._step_counter = 0

    def push_sample(self, channel: str, value: float) -> None:
        """Appends a new observation to the channel's circular buffer."""
        if channel not in self._buffers:
            self._buffers[channel] = deque(maxlen=self.max_window_size)
        self._buffers[channel].append(value)

    def get_buffer(self, channel: str) -> List[float]:
        """Returns the current buffer values for a channel."""
        return list(self._buffers.get(channel, []))

    def update(self, measurements: Dict[str, float], time_sec: Optional[float] = None) -> Dict[str, float]:
        """
        Ingests a single incoming telemetry packet, updates internal buffers,
        and computes all instantaneous and buffered causal features.
        """
        self._step_counter += 1
        t_curr = time_sec if time_sec is not None else float(self._step_counter)
        dt = (t_curr - self._last_time_sec) if self._last_time_sec is not None else 1.0
        dt = max(0.001, dt)
        self._last_time_sec = t_curr

        # Push measurements into buffers
        for k, v in measurements.items():
            if v is not None and not np.isnan(v):
                self.push_sample(k, float(v))

        features: Dict[str, float] = {}

        # 1. Crankshaft Rotational Features
        rpm = measurements.get("engine_speed_rpm", measurements.get("engine_rpm", measurements.get("E1 RPM")))
        if rpm is not None:
            buf_rpm = self.get_buffer("engine_speed_rpm") or self.get_buffer("engine_rpm") or self.get_buffer("E1 RPM")
            if len(buf_rpm) >= 2:
                r_mean = float(np.mean(buf_rpm))
                r_std = float(np.std(buf_rpm))
                features["rpm_stability_cv_10"] = float(r_std / max(100.0, r_mean))
                features["rpm_hunting_range_10"] = float(np.max(buf_rpm) - np.min(buf_rpm))
                d_omega = (buf_rpm[-1] - buf_rpm[-2]) * (2.0 * np.pi / 60.0)
                features["rotational_accel_rad_s2"] = float(d_omega / dt)
            else:
                features["rpm_stability_cv_10"] = 0.0
                features["rpm_hunting_range_10"] = 0.0
                features["rotational_accel_rad_s2"] = 0.0

        # 2. Thermal Dispersion Features
        cht_keys = ["cht_1_c", "cht_2_c", "cht_3_c", "cht_4_c"]
        cht_vals = [measurements[k] for k in cht_keys if k in measurements and measurements[k] is not None]
        if len(cht_vals) >= 2:
            features["cht_spread_c"] = float(np.max(cht_vals) - np.min(cht_vals))
            mean_cht = float(np.mean(cht_vals))
            for i, k in enumerate(cht_keys):
                if k in measurements:
                    features[f"{k}_balance_ratio"] = float(measurements[k] / max(10.0, mean_cht))

        egt_keys = ["egt_1_c", "egt_2_c", "egt_3_c", "egt_4_c"]
        egt_vals = [measurements[k] for k in egt_keys if k in measurements and measurements[k] is not None]
        if len(egt_vals) >= 2:
            features["egt_spread_c"] = float(np.max(egt_vals) - np.min(egt_vals))
            mean_egt = float(np.mean(egt_vals))
            for i, k in enumerate(egt_keys):
                if k in measurements:
                    features[f"{k}_balance_ratio"] = float(measurements[k] / max(50.0, mean_egt))

        # EGT to CHT Ratio
        avg_egt = measurements.get("egt_avg_c", np.mean(egt_vals) if egt_vals else None)
        avg_cht = measurements.get("cht_avg_c", np.mean(cht_vals) if cht_vals else None)
        if avg_egt is not None and avg_cht is not None:
            features["egt_to_cht_ratio"] = float(avg_egt / max(10.0, avg_cht))

        # 3. Pressure & Hydraulic Features
        oil_p = measurements.get("oil_pressure_bar")
        if oil_p is not None and rpm is not None:
            features["oil_pressure_to_rpm_ratio"] = float(oil_p / max(0.5, rpm / 1000.0))

        p_im = measurements.get("manifold_pressure_bar")
        p_amb = measurements.get("ambient_pressure_bar", 1.013)
        if p_im is not None:
            features["boost_pressure_ratio"] = float(p_im / max(0.2, p_amb))

        # 4. Operating Regime Classification
        th = measurements.get("throttle_pct", (rpm / 3880.0 * 100.0) if rpm else 65.0)
        if th < 18.0 or (rpm and rpm < 1200.0):
            regime = "IDLE"
        elif th > 88.0 or (rpm and rpm > 3600.0):
            regime = "TAKEOFF"
        elif th > 75.0:
            regime = "CLIMB"
        elif th < 40.0:
            regime = "DESCENT"
        elif 40.0 <= th < 60.0:
            regime = "LOITER"
        else:
            regime = "CRUISE"

        features["regime_code"] = {"IDLE": 0.0, "TAKEOFF": 1.0, "CLIMB": 2.0, "CRUISE": 3.0, "LOITER": 4.0, "DESCENT": 5.0}.get(regime, 3.0)

        # Baseline deviation for oil pressure
        regime_exp_oil = {"IDLE": 1.8, "TAKEOFF": 5.8, "CLIMB": 5.2, "CRUISE": 4.5, "LOITER": 4.0, "DESCENT": 3.2}.get(regime, 4.5)
        if oil_p is not None:
            features["oil_pressure_bar_cond_residual"] = float(oil_p - regime_exp_oil)

        return features
