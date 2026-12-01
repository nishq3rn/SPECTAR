"""
PROJECT SPECTAR - Telemetry Duplicate Detector
Identifies and rejects re-transmitted network frames while preserving stationary sensor physics.
"""

from typing import Set, Tuple, Optional
from collections import deque
import hashlib
from telemetry.ingestion.message_parser import TelemetryMessage


class DuplicateDetector:
    """Sliding-window hash ring-buffer for duplicate transmission suppression."""

    def __init__(self, history_capacity: int = 5000):
        self.history_capacity = history_capacity
        self._seen_signatures: Set[str] = set()
        self._signature_queue: deque[str] = deque(maxlen=history_capacity)

    def is_duplicate(self, message: TelemetryMessage) -> bool:
        """
        Computes packet signature and returns True if frame is a duplicate re-transmission.
        """
        sig = self._compute_signature(message)

        if sig in self._seen_signatures:
            return True

        # Evict oldest signature if at capacity
        if len(self._signature_queue) == self.history_capacity:
            oldest = self._signature_queue[0]
            self._seen_signatures.discard(oldest)

        self._seen_signatures.add(sig)
        self._signature_queue.append(sig)
        return False

    def _compute_signature(self, msg: TelemetryMessage) -> str:
        """Derives collision-resistant signature from message metadata and payload."""
        # 1. Message ID match if globally unique
        if msg.message_id and not msg.message_id.startswith("MSG_"):
            return f"ID_{msg.message_id}"

        # 2. Sequence number match if available
        if msg.sequence_number is not None:
            return f"SEQ_{msg.source_id}_{msg.sequence_number}"

        # 3. Content signature: source + timestamp + payload hash
        items = tuple(sorted((k, round(v, 4)) for k, v in msg.payload.items()))
        raw_repr = f"{msg.source_id}|{msg.timestamp:.4f}|{items}".encode("utf-8")
        return hashlib.sha256(raw_repr).hexdigest()

    def clear(self) -> None:
        """Clears detector history."""
        self._seen_signatures.clear()
        self._signature_queue.clear()
