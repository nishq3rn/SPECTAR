"""
PROJECT SPECTAR - Telemetry Packet Reordering Buffer
Re-sequences out-of-order packets within a bounded sliding window.
"""

from typing import List, Optional
import heapq
from telemetry.ingestion.message_parser import TelemetryMessage


class PacketReorderBuffer:
    """Bounded priority-queue buffer for resolving network packet jitter."""

    def __init__(self, buffer_capacity: int = 20, max_lateness_s: float = 0.50):
        self.buffer_capacity = buffer_capacity
        self.max_lateness_s = max_lateness_s
        self._heap: List[tuple[float, int, TelemetryMessage]] = []
        self._counter: int = 0
        self.last_emitted_timestamp: Optional[float] = None

    def push(self, message: TelemetryMessage) -> Optional[str]:
        """
        Inserts message into buffer.
        Returns: rejection_reason if rejected, None if accepted.
        """
        ts = message.timestamp

        # Reject if message is older than already emitted horizon
        if self.last_emitted_timestamp is not None:
            if ts < (self.last_emitted_timestamp - self.max_lateness_s):
                return f"Packet late by {self.last_emitted_timestamp - ts:.3f}s; exceeds max lateness threshold."

        self._counter += 1
        heapq.heappush(self._heap, (ts, self._counter, message))

        # If buffer exceeds capacity, force emit oldest
        return None

    def pop_ready(self) -> Optional[TelemetryMessage]:
        """Pops the next chronological packet if buffer threshold reached or forced."""
        if not self._heap:
            return None

        # If buffer is sufficiently filled, pop the earliest packet
        if len(self._heap) >= self.buffer_capacity // 2:
            ts, _, msg = heapq.heappop(self._heap)
            self.last_emitted_timestamp = ts
            return msg

        return None

    def flush(self) -> List[TelemetryMessage]:
        """Flushes all queued messages in strict chronological order."""
        ordered = []
        while self._heap:
            ts, _, msg = heapq.heappop(self._heap)
            self.last_emitted_timestamp = ts
            ordered.append(msg)
        return ordered

    def clear(self) -> None:
        """Clears buffer state."""
        self._heap.clear()
        self.last_emitted_timestamp = None
        self._counter = 0
