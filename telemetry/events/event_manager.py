"""
PROJECT SPECTAR - Telemetry Event Manager
Dispatches, records, filters, and broadcasts diagnostic and system events.
"""

from typing import List, Dict, Any, Callable, Optional
from collections import deque
import threading
from .event_schema import TelemetryEvent, EventSeverity, EventType


class EventManager:
    """Thread-safe event publishing and subscription broker."""

    def __init__(self, max_history_size: int = 5000):
        self.max_history_size = max_history_size
        self._history: deque[TelemetryEvent] = deque(maxlen=max_history_size)
        self._subscribers: List[Callable[[TelemetryEvent], None]] = []
        self._lock = threading.Lock()

    def publish(self, event: TelemetryEvent) -> None:
        """Publishes an event to memory buffer and notifies active subscribers."""
        with self._lock:
            self._history.append(event)
            subscribers_snapshot = list(self._subscribers)

        for callback in subscribers_snapshot:
            try:
                callback(event)
            except Exception:
                # Subscriber errors must not crash the event publisher
                pass

    def emit(
        self,
        event_type: EventType,
        severity: EventSeverity,
        subsystem: str,
        message: str,
        source_mode: str = "recorded",
        channel: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        engine_id: str = "AE330_SN_001",
    ) -> TelemetryEvent:
        """Convenience factory and dispatcher."""
        event = TelemetryEvent.create(
            event_type=event_type,
            severity=severity,
            subsystem=subsystem,
            message=message,
            source_mode=source_mode,
            channel=channel,
            details=details,
            engine_id=engine_id,
        )
        self.publish(event)
        return event

    def subscribe(self, callback: Callable[[TelemetryEvent], None]) -> None:
        """Registers a listener callback."""
        with self._lock:
            if callback not in self._subscribers:
                self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[TelemetryEvent], None]) -> None:
        """Unregisters a listener callback."""
        with self._lock:
            if callback in self._subscribers:
                self._subscribers.remove(callback)

    def get_recent_events(
        self,
        limit: int = 100,
        severity: Optional[str] = None,
        event_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Queries recent events with optional severity or type filtering."""
        with self._lock:
            events = list(self._history)

        if severity:
            events = [e for e in events if e.severity == severity]
        if event_type:
            events = [e for e in events if e.event_type == event_type]

        return [e.to_dict() for e in events[-limit:]]

    def clear(self) -> None:
        """Clears in-memory event history."""
        with self._lock:
            self._history.clear()


# Default singleton instance for application-wide event dispatch
default_event_manager = EventManager()
