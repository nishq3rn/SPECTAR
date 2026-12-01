"""
PROJECT SPECTAR - Telemetry Feature Window Buffer & Trigger
Assembles sliding time-window features from streaming observations.
"""

from typing import Dict, List, Any, Optional
from collections import deque
import numpy as np

from telemetry.ingestion.message_parser import TelemetryMessage


class FeatureTrigger:
    """Sliding-window buffer calculating rolling feature representations for AI models."""

    def __init__(self, window_size: int = 15):
        self.window_size = window_size
        self._buffer: deque[Dict[str, float]] = deque(maxlen=window_size)
        self._timestamps: deque[float] = deque(maxlen=window_size)

    def push(self, message: TelemetryMessage) -> bool:
        """
        Appends observation to window buffer.
        Returns: True if sliding window has sufficient samples for inference.
        """
        self._buffer.append(message.payload)
        self._timestamps.append(message.timestamp)
        return len(self._buffer) >= self.window_size

    def is_ready(self) -> bool:
        """Returns True if the required feature window is completely populated."""
        return len(self._buffer) >= self.window_size

    def get_features(self) -> Optional[Dict[str, float]]:
        """
        Extracts temporal and statistical features across current window:
        mean, std, min, max, rate of change.
        """
        if not self.is_ready():
            return None

        features: Dict[str, float] = {}
        # Collect all channels present in window
        all_keys = set()
        for frame in self._buffer:
            all_keys.update(frame.keys())

        dt = max(0.01, self._timestamps[-1] - self._timestamps[0])

        for key in all_keys:
            vals = [frame[key] for frame in self._buffer if key in frame]
            if len(vals) < 3:
                continue

            arr = np.array(vals, dtype=float)
            features[f"{key}_mean"] = float(np.mean(arr))
            features[f"{key}_std"] = float(np.std(arr))
            features[f"{key}_min"] = float(np.min(arr))
            features[f"{key}_max"] = float(np.max(arr))
            features[f"{key}_latest"] = float(arr[-1])
            features[f"{key}_roc"] = float((arr[-1] - arr[0]) / dt)

            # Pass current latest measurement directly as well for point models
            features[key] = float(arr[-1])

        return features

    def clear(self) -> None:
        self._buffer.clear()
        self._timestamps.clear()
