"""
PROJECT SPECTAR - In-Memory Health History Buffer
Maintains sliding-window time-series buffers of EngineHealthAssessments
for immediate UI graphs, moving statistics, and downsampled telemetry.
"""

from typing import List, Dict, Optional
from collections import deque
from diagnostics.health.health_state import EngineHealthAssessment


class HealthHistoryBuffer:
    """Bounded circular buffer storing recent assessments per engine."""

    def __init__(self, capacity: int = 500):
        self.capacity = capacity
        # Map: engine_id -> deque of EngineHealthAssessment
        self.buffers: Dict[str, deque] = {}

    def append(self, assessment: EngineHealthAssessment):
        eid = assessment.engine_id
        if eid not in self.buffers:
            self.buffers[eid] = deque(maxlen=self.capacity)
        self.buffers[eid].append(assessment)

    def get_latest(self, engine_id: str) -> Optional[EngineHealthAssessment]:
        if engine_id in self.buffers and self.buffers[engine_id]:
            return self.buffers[engine_id][-1]
        return None

    def get_history(self, engine_id: str, limit: int = 100) -> List[EngineHealthAssessment]:
        if engine_id not in self.buffers:
            return []
        items = list(self.buffers[engine_id])
        return items[-limit:]

    def clear(self):
        self.buffers.clear()


default_health_history_buffer = HealthHistoryBuffer()
