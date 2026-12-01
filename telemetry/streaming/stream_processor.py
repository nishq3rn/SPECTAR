"""
PROJECT SPECTAR - Real-Time Telemetry Stream Processor
Consumes messages from queue and dispatches to digital-twin and AI inference pipelines.
"""

from typing import Optional, Callable
import threading
import time
import logging

from .message_queue import BoundedMessageQueue
from telemetry.ingestion.message_parser import TelemetryMessage

logger = logging.getLogger("spectar.telemetry.processor")


class StreamProcessor:
    """Active background worker consuming from telemetry queue."""

    def __init__(
        self,
        queue: BoundedMessageQueue,
        on_message_callback: Optional[Callable[[TelemetryMessage], None]] = None,
    ):
        self.queue = queue
        self.on_message_callback = on_message_callback
        self._is_running: bool = False
        self._thread: Optional[threading.Thread] = None
        self.processed_count: int = 0
        self.error_count: int = 0

    def start(self) -> None:
        """Starts worker thread."""
        if self._is_running:
            return
        self._is_running = True
        self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="TelemetryProcessor")
        self._thread.start()

    def stop(self, timeout_s: float = 2.0) -> None:
        """Stops worker thread gracefully."""
        self._is_running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout_s)

    def _worker_loop(self) -> None:
        while self._is_running:
            try:
                msg = self.queue.get(timeout_s=0.2)
                if msg is not None:
                    if self.on_message_callback:
                        self.on_message_callback(msg)
                    self.processed_count += 1
            except Exception as e:
                self.error_count += 1
                logger.error(f"Error processing telemetry message: {e}")

    def process_one_now(self) -> bool:
        """Synchronously processes one queued message (useful for testing & deterministic replay)."""
        msg = self.queue.get(timeout_s=0.01)
        if msg is not None:
            if self.on_message_callback:
                self.on_message_callback(msg)
            self.processed_count += 1
            return True
        return False

    def get_status(self) -> dict:
        """Returns runtime execution and queue status."""
        return {
            "is_running": self._is_running,
            "processed_count": self.processed_count,
            "error_count": self.error_count,
            "queue_depth": self.queue.size(),
            "dropped_count": self.queue.total_dropped,
        }
