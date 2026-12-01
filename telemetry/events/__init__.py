"""
PROJECT SPECTAR - Event Foundations Package
"""

from .event_schema import TelemetryEvent, EventSeverity, EventType
from .event_manager import EventManager, default_event_manager

__all__ = [
    "TelemetryEvent",
    "EventSeverity",
    "EventType",
    "EventManager",
    "default_event_manager",
]
