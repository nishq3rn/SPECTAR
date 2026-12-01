"""
PROJECT SPECTAR - Test AI Telemetry Integration
Verifies sliding feature window triggers, model dispatch, and prediction validation.
"""

import pytest
from telemetry.ai_integration.feature_trigger import FeatureTrigger
from telemetry.ai_integration.inference_dispatcher import InferenceDispatcher
from telemetry.ai_integration.prediction_validator import PredictionValidator
from telemetry.ingestion.message_parser import TelemetryMessage
from ml.models.base_model import PredictionOutput


def test_feature_trigger_windowing():
    trigger = FeatureTrigger(window_size=5)

    assert trigger.is_ready() is False
    assert trigger.get_features() is None

    for i in range(4):
        msg = TelemetryMessage(
            message_id=f"M_{i}",
            source_id="S",
            source_mode="recorded",
            timestamp=float(i),
            payload={"engine_speed_rpm": 2000.0 + i * 10, "oil_pressure_bar": 4.5},
        )
        assert trigger.push(msg) is False

    # 5th sample completes the window
    msg5 = TelemetryMessage(
        message_id="M_4",
        source_id="S",
        source_mode="recorded",
        timestamp=4.0,
        payload={"engine_speed_rpm": 2040.0, "oil_pressure_bar": 4.5},
    )
    assert trigger.push(msg5) is True
    assert trigger.is_ready() is True

    features = trigger.get_features()
    assert features is not None
    assert "engine_speed_rpm_mean" in features
    assert "engine_speed_rpm_std" in features
    assert "engine_speed_rpm_roc" in features
    assert "engine_speed_rpm_latest" in features
    assert features["engine_speed_rpm_latest"] == 2040.0


def test_prediction_validator():
    valid_pred = PredictionOutput(
        prediction_id="PRED_001",
        task="ANOMALY_DETECTION",
        model_id="ISOLATION_FOREST_V1",
        model_version="1.0.0",
        dataset_domain="AERO_PISTON",
        timestamp=1700000000.0,
        prediction={"is_anomaly": False},
        scores={"anomaly_score": 0.12},
    )
    is_valid, errors = PredictionValidator.validate_prediction(valid_pred)
    assert is_valid is True
    assert len(errors) == 0

    invalid_pred = PredictionOutput(
        prediction_id="",
        task="",
        model_id="",
        model_version="",
        dataset_domain="",
        timestamp=-1.0,
        prediction={},
        scores={},
    )
    is_valid_inv, errors_inv = PredictionValidator.validate_prediction(invalid_pred)
    assert is_valid_inv is False
    assert len(errors_inv) >= 3


def test_inference_dispatcher_execution():
    trigger = FeatureTrigger(window_size=3)
    dispatcher = InferenceDispatcher(feature_trigger=trigger)

    # Push 3 messages to trigger inference
    for i in range(3):
        msg = TelemetryMessage(
            message_id=f"INF_{i}",
            source_id="TEST",
            source_mode="recorded",
            timestamp=float(i * 0.1),
            payload={
                "engine_speed_rpm": 2100.0,
                "manifold_pressure_bar": 1.25,
                "oil_temperature_c": 85.0,
                "coolant_temperature_c": 82.0,
                "oil_pressure_bar": 4.5,
                "fuel_flow_lph": 24.0,
            },
        )
        pred = dispatcher.process_message(msg, task_id="ANOMALY_DETECTION")

    # On the 3rd sample, inference executes
    assert pred is not None
    assert pred.task == "ANOMALY_DETECTION"
    assert dispatcher.get_latest_prediction("ANOMALY_DETECTION") is not None
