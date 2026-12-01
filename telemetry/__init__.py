"""
PROJECT SPECTAR - Telemetry & State Updating Architecture (Phase 8)
Modular pipeline connecting real, simulated, and historical telemetry to the Digital Twin Core.
"""

from telemetry.events.event_schema import TelemetryEvent, EventSeverity, EventType
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.ingestion.message_parser import TelemetryMessage, MessageParser
from telemetry.ingestion.schema_validator import TelemetrySchemaValidator
from telemetry.ingestion.unit_validator import UnitValidator
from telemetry.ingestion.sensor_mapper import SensorMapper
from telemetry.ingestion.ingestion_service import IngestionService, IngestionResult
from telemetry.synchronisation.timestamp_manager import TimestampManager
from telemetry.synchronisation.ordering import PacketReorderBuffer
from telemetry.synchronisation.duplicate_detector import DuplicateDetector
from telemetry.synchronisation.multirate_aligner import MultiRateAligner, AlignedFrame
from telemetry.quality.sensor_quality import QualityStatus, ChannelQualityReport
from telemetry.quality.stream_validator import StreamValidator
from telemetry.quality.quality_events import QualityEventDispatcher
from telemetry.streaming.backpressure import BackpressurePolicy
from telemetry.streaming.message_queue import BoundedMessageQueue
from telemetry.streaming.stream_processor import StreamProcessor
from telemetry.storage.telemetry_repository import TelemetryRepository
from telemetry.storage.state_history_repository import StateHistoryRepository
from telemetry.storage.event_repository import EventRepository
from telemetry.twin_integration.state_versioning import StateVersionTracker
from telemetry.twin_integration.measurement_updater import MeasurementUpdater
from telemetry.twin_integration.residual_processor import ResidualProcessor
from telemetry.twin_integration.twin_update_service import TwinUpdateService, TwinUpdateResult
from telemetry.ai_integration.prediction_validator import PredictionValidator
from telemetry.ai_integration.feature_trigger import FeatureTrigger
from telemetry.ai_integration.inference_dispatcher import InferenceDispatcher
from telemetry.sources.live_source_interface import BaseLiveSource, LiveConnectionStatus, MockLiveSourceGateway
from telemetry.sources.simulation_adapter import SimulationAdapter
from telemetry.sources.recorded_replay import RecordedReplayAdapter

__all__ = [
    "TelemetryEvent",
    "EventSeverity",
    "EventType",
    "EventManager",
    "default_event_manager",
    "TelemetryMessage",
    "MessageParser",
    "TelemetrySchemaValidator",
    "UnitValidator",
    "SensorMapper",
    "IngestionService",
    "IngestionResult",
    "TimestampManager",
    "PacketReorderBuffer",
    "DuplicateDetector",
    "MultiRateAligner",
    "AlignedFrame",
    "QualityStatus",
    "ChannelQualityReport",
    "StreamValidator",
    "QualityEventDispatcher",
    "BackpressurePolicy",
    "BoundedMessageQueue",
    "StreamProcessor",
    "TelemetryRepository",
    "StateHistoryRepository",
    "EventRepository",
    "StateVersionTracker",
    "MeasurementUpdater",
    "ResidualProcessor",
    "TwinUpdateService",
    "TwinUpdateResult",
    "PredictionValidator",
    "FeatureTrigger",
    "InferenceDispatcher",
    "BaseLiveSource",
    "LiveConnectionStatus",
    "MockLiveSourceGateway",
    "SimulationAdapter",
    "RecordedReplayAdapter",
]
