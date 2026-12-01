"""
PROJECT SPECTAR - Temporal Diagnosis Subsystem
"""

from .persistence_monitor import PersistenceMonitor, default_persistence_monitor
from .trend_analysis import TrendAnalyzer, default_trend_analyzer
from .hysteresis import HysteresisFilter, default_hysteresis_filter
from .event_correlation import FlightRegime, EventCorrelator, default_event_correlator

__all__ = [
    "PersistenceMonitor",
    "default_persistence_monitor",
    "TrendAnalyzer",
    "default_trend_analyzer",
    "HysteresisFilter",
    "default_hysteresis_filter",
    "FlightRegime",
    "EventCorrelator",
    "default_event_correlator",
]
