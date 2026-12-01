"""
PROJECT SPECTAR - Digital Twin State Update Service
Coordinates real-time telemetry observation ingestion with Phase 7 DigitalTwinCore.
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass
import logging

from physics.digital_twin.twin_core import DigitalTwinCore
from physics.engine.engine_state import EngineState, EngineOutputs
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.quality.sensor_quality import ChannelQualityReport
from .state_versioning import StateVersionTracker
from .measurement_updater import MeasurementUpdater
from .residual_processor import ResidualProcessor
from telemetry.storage.state_history_repository import StateHistoryRepository
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity

logger = logging.getLogger("spectar.telemetry.twin")


@dataclass
class TwinUpdateResult:
    """Outcome of a digital-twin state update."""
    success: bool
    state_version: int
    timestamp: float
    engine_id: str
    source_mode: str
    outputs: Optional[EngineOutputs] = None
    snapshot_id: Optional[str] = None
    error_message: Optional[str] = None

    @property
    def health_index(self) -> float:
        return self.outputs.health_index if self.outputs else 1.0


class TwinUpdateService:
    """Central interface connecting incoming telemetry to the physics digital-twin observer."""

    def __init__(
        self,
        twin_core: Optional[DigitalTwinCore] = None,
        version_tracker: Optional[StateVersionTracker] = None,
        state_repo: Optional[StateHistoryRepository] = None,
        residual_processor: Optional[ResidualProcessor] = None,
        event_manager: Optional[EventManager] = None,
    ):
        self.twin_core = twin_core or DigitalTwinCore()
        self.version_tracker = version_tracker or StateVersionTracker()
        self.state_repo = state_repo or StateHistoryRepository()
        self.residual_processor = residual_processor or ResidualProcessor(event_manager)
        self.event_manager = event_manager or default_event_manager
        self.latest_telemetry_timestamp: float = 0.0

    @property
    def state_tracker(self) -> StateVersionTracker:
        return self.version_tracker

    def get_latest_snapshot(self) -> Optional[Dict[str, Any]]:
        """Returns the latest state snapshot dictionary for API serialization."""
        outputs = self.twin_core.get_latest_output()
        if not outputs:
            return None
        engine_id = "AE330_UAV_001"
        ver = self.version_tracker.get_current_version(engine_id)
        return {
            "state_version": ver,
            "timestamp": outputs.timestamp_s,
            "health_index": outputs.health_index,
            "diagnostic_advisory": outputs.diagnostic_advisory,
            "is_valid": outputs.state.is_valid,
            "state_vector": outputs.state.to_dict(),
            "residuals": outputs.residuals,
            "z_scores": outputs.normalized_z_residuals,
        }

    def update_from_message(
        self,
        message: TelemetryMessage,
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
    ) -> TwinUpdateResult:
        """
        Applies a validated telemetry message to the digital twin state.
        Guarantees that invalid or stale measurements do not corrupt current twin state.
        """
        current_state = self.twin_core.get_current_state()
        clock_ref = max(self.latest_telemetry_timestamp, current_state.timestamp_s)

        # Stale timestamp rejection: do not apply older observation to newer state
        if message.timestamp < (clock_ref - 0.05):
            err = (
                f"Rejected stale telemetry timestamp {message.timestamp:.3f}s; "
                f"twin current clock is {clock_ref:.3f}s."
            )
            self.event_manager.emit(
                event_type=EventType.TIME_REVERSAL_DETECTED,
                severity=EventSeverity.WARNING,
                subsystem="TWIN_UPDATER",
                message=err,
                source_mode=message.source_mode,
                engine_id=message.engine_id,
            )
            return TwinUpdateResult(
                success=False,
                state_version=self.version_tracker.get_current_version(message.engine_id),
                timestamp=clock_ref,
                engine_id=message.engine_id,
                source_mode=message.source_mode,
                error_message=err,
            )

        # Filter quality issues from twin payload
        twin_packet = MeasurementUpdater.prepare_twin_packet(message, quality_reports)

        try:
            # Execute Phase 7 DigitalTwinCore observer update
            outputs = self.twin_core.update_from_telemetry(twin_packet)
            next_version = self.version_tracker.next_version(message.engine_id)
            self.latest_telemetry_timestamp = max(self.latest_telemetry_timestamp, message.timestamp)

            # Audit innovation residuals
            self.residual_processor.evaluate_residuals(
                outputs=outputs,
                engine_id=message.engine_id,
                source_mode=message.source_mode,
            )

            # Persist state snapshot
            snapshot_id = self.state_repo.save_snapshot(
                engine_id=message.engine_id,
                state_version=next_version,
                timestamp=outputs.timestamp_s,
                source_mode=message.source_mode,
                state_dict=outputs.state.to_dict(),
                residuals=outputs.residuals,
                z_scores=outputs.normalized_z_residuals,
                health_index=outputs.health_index,
                diagnostic_advisory=outputs.diagnostic_advisory,
                validity_status=outputs.state.validity_status,
                is_valid=outputs.state.is_valid,
            )

            # Emit state updated event
            self.event_manager.emit(
                event_type=EventType.TWIN_STATE_UPDATED,
                severity=EventSeverity.INFO,
                subsystem="TWIN_UPDATER",
                message=f"Digital twin state version {next_version} committed (Health: {outputs.health_index:.1f}).",
                source_mode=message.source_mode,
                engine_id=message.engine_id,
                details={
                    "state_version": next_version,
                    "health_index": outputs.health_index,
                    "rpm": outputs.state.engine_speed_rpm,
                    "map_bar": outputs.state.manifold_pressure_bar,
                },
            )

            return TwinUpdateResult(
                success=True,
                state_version=next_version,
                timestamp=outputs.timestamp_s,
                engine_id=message.engine_id,
                source_mode=message.source_mode,
                outputs=outputs,
                snapshot_id=snapshot_id,
            )

        except Exception as e:
            err_msg = f"Digital twin update exception: {e}"
            logger.error(err_msg)
            self.event_manager.emit(
                event_type=EventType.TWIN_STATE_INVALID,
                severity=EventSeverity.ERROR,
                subsystem="TWIN_UPDATER",
                message=err_msg,
                source_mode=message.source_mode,
                engine_id=message.engine_id,
            )
            return TwinUpdateResult(
                success=False,
                state_version=self.version_tracker.get_current_version(message.engine_id),
                timestamp=current_state.timestamp_s,
                engine_id=message.engine_id,
                source_mode=message.source_mode,
                error_message=err_msg,
            )

    def get_latest_state(self) -> EngineState:
        return self.twin_core.get_current_state()

    def get_latest_outputs(self) -> Optional[EngineOutputs]:
        return self.twin_core.get_latest_output()

    def reset(self, initial_state: Optional[EngineState] = None) -> None:
        self.twin_core.reset(initial_state)
        self.version_tracker.reset()
        self.latest_telemetry_timestamp = 0.0
