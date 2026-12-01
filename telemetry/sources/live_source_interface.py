"""
PROJECT SPECTAR - Live Source Interface (Hardware Contract)
Prepares network/serial abstraction for future physical sensor telemetry ingestion.
Explicitly documents unverified hardware connectivity until real hardware is bound.
"""

from typing import Dict, Any, Optional, Callable
from abc import ABC, abstractmethod
from dataclasses import dataclass
import time


@dataclass
class LiveConnectionStatus:
    is_connected: bool = False
    transport_protocol: str = "REST_WEBSOCKET_GATEWAY"
    hardware_verified: bool = False
    status_narrative: str = "Live hardware interface ready for binding; physical connection unverified."
    bytes_received: int = 0
    packets_received: int = 0
    last_heartbeat: Optional[float] = None


class BaseLiveSource(ABC):
    """Abstract interface for physical telemetry transceivers."""

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def get_status(self) -> LiveConnectionStatus:
        pass


class MockLiveSourceGateway(BaseLiveSource):
    """
    Reference mock implementation of the live telemetry receiver.
    Verifies network buffer parsing while explicitly declaring hardware unverified.
    """

    def __init__(self, port: int = 8080):
        self.port = port
        self.status = LiveConnectionStatus()
        self._callback: Optional[Callable[[Dict[str, Any]], None]] = None

    def connect(self) -> bool:
        self.status.is_connected = True
        self.status.last_heartbeat = time.time()
        self.status.status_narrative = (
            f"Mock live listener bound on port {self.port}. Physical flight hardware remains unverified."
        )
        return True

    def disconnect(self) -> None:
        self.status.is_connected = False
        self.status.status_narrative = "Live interface disconnected."

    def get_status(self) -> LiveConnectionStatus:
        return self.status

    def inject_mock_packet(self, packet: Dict[str, Any]) -> None:
        """Simulates incoming network datagram for integration tests."""
        if self.status.is_connected:
            self.status.packets_received += 1
            self.status.last_heartbeat = time.time()
            if self._callback:
                self._callback(packet)

    def set_packet_callback(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        self._callback = callback
