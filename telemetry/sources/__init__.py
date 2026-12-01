"""
PROJECT SPECTAR - Telemetry Sources Package
Provides adapters for recorded historical data, physics simulations, and live gateways.
"""

from telemetry.sources.live_source_interface import (
    BaseLiveSource,
    LiveConnectionStatus,
    MockLiveSourceGateway,
)
from telemetry.sources.simulation_adapter import SimulationAdapter
from telemetry.sources.recorded_replay import RecordedReplayAdapter

__all__ = [
    "BaseLiveSource",
    "LiveConnectionStatus",
    "MockLiveSourceGateway",
    "SimulationAdapter",
    "RecordedReplayAdapter",
]
