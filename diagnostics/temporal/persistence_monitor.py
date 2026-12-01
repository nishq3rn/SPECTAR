"""
PROJECT SPECTAR - Temporal Persistence Monitor
Filters out transient anomalies and noise spikes by requiring physical disturbances
to persist across a minimum number of frames or time duration.
"""

from typing import Dict, Optional


class PersistenceMonitor:
    """Tracks continuous persistence counts and durations for signal events."""

    def __init__(self, min_frames: int = 3, min_duration_s: float = 1.5):
        self.min_frames = min_frames
        self.min_duration_s = min_duration_s
        # Map: event_key -> {"count": int, "first_ts": float, "last_ts": float}
        self.trackers: Dict[str, Dict[str, float]] = {}

    def update(self, event_key: str, is_active: bool, timestamp: float) -> bool:
        """
        Updates persistence state for a given event key.
        Returns:
            True if the event has satisfied BOTH min_frames AND min_duration_s, False otherwise.
        """
        if not is_active:
            if event_key in self.trackers:
                del self.trackers[event_key]
            return False

        if event_key not in self.trackers:
            self.trackers[event_key] = {
                "count": 1,
                "first_ts": timestamp,
                "last_ts": timestamp,
            }
        else:
            tr = self.trackers[event_key]
            tr["count"] += 1
            tr["last_ts"] = timestamp

        tr = self.trackers[event_key]
        duration = tr["last_ts"] - tr["first_ts"]
        is_persistent = (tr["count"] >= self.min_frames) and (duration >= self.min_duration_s or self.min_duration_s <= 0.0)
        return is_persistent

    def get_duration(self, event_key: str) -> float:
        if event_key in self.trackers:
            tr = self.trackers[event_key]
            return tr["last_ts"] - tr["first_ts"]
        return 0.0

    def reset(self):
        self.trackers.clear()


default_persistence_monitor = PersistenceMonitor()
