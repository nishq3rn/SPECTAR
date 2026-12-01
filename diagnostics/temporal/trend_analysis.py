"""
PROJECT SPECTAR - Temporal Trend Analysis
Computes rates of change (derivatives), linear regressions over rolling time windows,
and detects rapid health degradation velocity.
"""

from typing import List, Tuple, Dict, Optional
from collections import deque
import numpy as np


class TrendAnalyzer:
    """Calculates linear slopes and trend projections over rolling time series buffers."""

    def __init__(self, max_points: int = 120):
        self.max_points = max_points
        # Map: series_name -> deque of (timestamp, value)
        self.buffers: Dict[str, deque] = {}

    def push(self, series_name: str, timestamp: float, value: float):
        if series_name not in self.buffers:
            self.buffers[series_name] = deque(maxlen=self.max_points)
        self.buffers[series_name].append((timestamp, value))

    def compute_slope(self, series_name: str, window_seconds: float = 30.0) -> float:
        """
        Computes the linear rate of change (units per second) over the trailing window_seconds.
        """
        if series_name not in self.buffers or len(self.buffers[series_name]) < 2:
            return 0.0

        buf = self.buffers[series_name]
        now = buf[-1][0]
        cutoff = now - window_seconds

        pts = [(t, v) for t, v in buf if t >= cutoff]
        if len(pts) < 2:
            return 0.0

        times = np.array([p[0] for p in pts])
        values = np.array([p[1] for p in pts])

        # Shift times so t0 = 0 to avoid numerical instability
        t_rel = times - times[0]
        if np.max(t_rel) <= 1e-6:
            return 0.0

        # Linear regression slope: cov(t, v) / var(t)
        cov = np.cov(t_rel, values, bias=True)
        var_t = np.var(t_rel)
        if var_t <= 1e-9:
            return 0.0

        slope = cov[0, 1] / var_t
        return float(slope)

    def is_degrading_rapidly(self, series_name: str, threshold_rate_per_min: float = -5.0) -> bool:
        """
        Checks if the rate of degradation (e.g. EHI loss per minute) exceeds a safety threshold.
        """
        slope_per_sec = self.compute_slope(series_name, window_seconds=60.0)
        slope_per_min = slope_per_sec * 60.0
        return slope_per_min <= threshold_rate_per_min

    def clear(self):
        self.buffers.clear()


default_trend_analyzer = TrendAnalyzer()
