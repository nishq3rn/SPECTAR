"""
PROJECT SPECTAR - Digital Twin State Versioning
Provides monotonic state version numbering and traceability across updates.
"""

from typing import Dict
import threading


class StateVersionTracker:
    """Tracks monotonic state versions per engine instance."""

    def __init__(self):
        self._versions: Dict[str, int] = {}
        self._lock = threading.Lock()

    def get_current_version(self, engine_id: str = "AE330_SN_001") -> int:
        with self._lock:
            return self._versions.get(engine_id, 0)

    @property
    def current_version(self) -> int:
        """Default engine current version."""
        return self.get_current_version()

    def next_version(self, engine_id: str = "AE330_SN_001") -> int:
        """Increments and returns next monotonic version number."""
        with self._lock:
            current = self._versions.get(engine_id, 0)
            next_ver = current + 1
            self._versions[engine_id] = next_ver
            return next_ver

    def reset(self, engine_id: str = "AE330_SN_001") -> None:
        with self._lock:
            self._versions[engine_id] = 0
