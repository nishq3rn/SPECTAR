"""
PROJECT SPECTAR - AI Inference Dispatcher
Routes streaming features to Phase 6 PredictionService and manages prediction validation.
"""

from typing import Dict, Any, Optional, List
import time
import logging

from ml.inference.prediction_service import PredictionService
from ml.models.base_model import PredictionOutput
from .feature_trigger import FeatureTrigger
from .prediction_validator import PredictionValidator
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.events.event_manager import EventManager, default_event_manager
from telemetry.events.event_schema import EventType, EventSeverity

logger = logging.getLogger("spectar.telemetry.ai")


class InferenceDispatcher:
    """Connects streaming observations to Phase 6 machine learning models."""

    def __init__(
        self,
        prediction_service: Optional[PredictionService] = None,
        feature_trigger: Optional[FeatureTrigger] = None,
        event_manager: Optional[EventManager] = None,
    ):
        self.prediction_service = prediction_service or PredictionService()
        self.feature_trigger = feature_trigger or FeatureTrigger(window_size=10)
        self.event_manager = event_manager or default_event_manager
        self.latest_predictions: Dict[str, PredictionOutput] = {}

    def process_message(
        self,
        message: TelemetryMessage,
        task_id: str = "ANOMALY_DETECTION",
        model_id: Optional[str] = None,
        domain: str = "AERO_PISTON",
    ) -> Optional[PredictionOutput]:
        """
        Appends message to feature buffer and triggers inference when window is ready.
        Returns: PredictionOutput if inference executed, None if waiting for window.
        """
        is_ready = self.feature_trigger.push(message)
        if not is_ready:
            return None

        features = self.feature_trigger.get_features()
        if not features:
            return None

        start_time = time.time()
        try:
            # Dispatch to Phase 6 PredictionService
            pred = self.prediction_service.predict(
                task_id=task_id,
                telemetry=features,
                model_id=model_id,
                domain=domain,
            )

            is_valid, validation_errors = PredictionValidator.validate_prediction(pred)
            inference_time_ms = round((time.time() - start_time) * 1000.0, 2)

            if not is_valid:
                err_msg = f"Prediction validation failed: {'; '.join(validation_errors)}"
                self.event_manager.emit(
                    event_type=EventType.AI_INFERENCE_FAILED,
                    severity=EventSeverity.WARNING,
                    subsystem="AI_DISPATCHER",
                    message=err_msg,
                    source_mode=message.source_mode,
                    engine_id=message.engine_id,
                )
                return pred

            self.latest_predictions[task_id] = pred

            # Emit inference completed event
            self.event_manager.emit(
                event_type=EventType.AI_INFERENCE_COMPLETED,
                severity=EventSeverity.INFO,
                subsystem="AI_DISPATCHER",
                message=f"Model {pred.model_id} executed task {task_id} in {inference_time_ms}ms.",
                source_mode=message.source_mode,
                engine_id=message.engine_id,
                details={
                    "prediction_id": pred.prediction_id,
                    "task": task_id,
                    "model_id": pred.model_id,
                    "latency_ms": inference_time_ms,
                    "prediction": pred.prediction,
                },
            )

            return pred

        except Exception as e:
            logger.error(f"Inference dispatcher error for task {task_id}: {e}")
            self.event_manager.emit(
                event_type=EventType.AI_INFERENCE_FAILED,
                severity=EventSeverity.ERROR,
                subsystem="AI_DISPATCHER",
                message=f"Inference exception: {e}",
                source_mode=message.source_mode,
                engine_id=message.engine_id,
            )
            return None

    def get_latest_prediction(self, task_id: str) -> Optional[PredictionOutput]:
        return self.latest_predictions.get(task_id)

    def reset(self) -> None:
        self.feature_trigger.clear()
        self.latest_predictions.clear()
