"""
PROJECT SPECTAR - Bounded In-Memory Telemetry Queue
Thread-safe and async-capable FIFO queue with strict capacity limits and backpressure handling.
"""

from typing import Optional, Dict, Any
from collections import deque
import threading
import time
from .backpressure import BackpressurePolicy
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity


class BoundedMessageQueue:
    """Bounded, thread-safe message queue for ingestion and worker decoupling."""

    def __init__(
        self,
        capacity: int = 5000,
        policy: BackpressurePolicy = BackpressurePolicy.DROP_OLDEST,
        event_manager: Optional[EventManager] = None,
    ):
        self.capacity = capacity
        self.policy = policy
        self.event_manager = event_manager or default_event_manager

        self._queue: deque[TelemetryMessage] = deque()
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)

        self.total_enqueued: int = 0
        self.total_dequeued: int = 0
        self.total_dropped: int = 0
        self._backpressure_warned: bool = False

    def put(self, message: TelemetryMessage, timeout_s: float = 1.0) -> bool:
        """
        Puts a message into the bounded queue according to configured policy.
        Returns: True if accepted, False if dropped or timed out.
        """
        with self._cond:
            if len(self._queue) >= self.capacity:
                if self.policy == BackpressurePolicy.DROP_OLDEST:
                    self._queue.popleft()
                    self.total_dropped += 1
                    self._queue.append(message)
                    self.total_enqueued += 1
                    self._check_backpressure_threshold()
                    self._cond.notify()
                    return True

                elif self.policy == BackpressurePolicy.DROP_LATEST:
                    self.total_dropped += 1
                    self._check_backpressure_threshold()
                    return False

                elif self.policy == BackpressurePolicy.BLOCK:
                    # Wait for consumer to free space
                    start_t = time.time()
                    while len(self._queue) >= self.capacity:
                        rem = timeout_s - (time.time() - start_t)
                        if rem <= 0.0:
                            self.total_dropped += 1
                            return False
                        self._cond.wait(timeout=rem)

                    self._queue.append(message)
                    self.total_enqueued += 1
                    self._cond.notify()
                    return True

            # Normal enqueue when below capacity
            self._queue.append(message)
            self.total_enqueued += 1
            self._check_backpressure_threshold()
            self._cond.notify()
            return True

    def get(self, timeout_s: float = 0.5) -> Optional[TelemetryMessage]:
        """Pulls next message from queue, waiting up to timeout_s."""
        with self._cond:
            if not self._queue:
                self._cond.wait(timeout=timeout_s)
                if not self._queue:
                    return None

            msg = self._queue.popleft()
            self.total_dequeued += 1

            # Reset backpressure flag if occupancy dropped below 50%
            if self._backpressure_warned and len(self._queue) < (self.capacity * 0.5):
                self._backpressure_warned = False

            self._cond.notify()
            return msg

    def _check_backpressure_threshold(self) -> None:
        """Emits event if queue occupancy exceeds 80%."""
        occupancy = len(self._queue) / self.capacity
        if occupancy >= 0.80 and not self._backpressure_warned:
            self._backpressure_warned = True
            self.event_manager.emit(
                event_type=EventType.QUEUE_BACKPRESSURE_ACTIVE,
                severity=EventSeverity.WARNING,
                subsystem="STREAMING_QUEUE",
                message=f"Queue occupancy reached {occupancy*100:.1f}% ({len(self._queue)}/{self.capacity}).",
                details={
                    "occupancy_pct": round(occupancy * 100, 1),
                    "policy": self.policy.value,
                    "dropped_count": self.total_dropped,
                },
            )

    def size(self) -> int:
        with self._lock:
            return len(self._queue)

    def is_empty(self) -> bool:
        with self._lock:
            return len(self._queue) == 0

    def clear(self) -> None:
        with self._cond:
            self._queue.clear()
            self._backpressure_warned = False
            self._cond.notify_all()
