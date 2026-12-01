"""
Tests for Phase 9 AI Anomaly & Fault Classifier Model Integration.
"""

import pytest
from diagnostics.evidence.evidence_collector import EvidenceCollector
from diagnostics.evidence.evidence_schema import EvidenceSourceType, EvidencePolarity
from ml.models.base_model import PredictionOutput


def test_ai_fault_classifier_evidence_generation():
    collector = EvidenceCollector()

    pred = PredictionOutput(
        prediction_id="PRED_001",
        task="FAULT_CLASSIFICATION",
        model_id="RandomForestClassifier_v1",
        model_version="1.0.0",
        timestamp=10.0,
        dataset_domain="AERO_PISTON",
        prediction="OIL_PRESSURE_LOSS",
        scores={"OIL_PRESSURE_LOSS": 0.89, "NOMINAL": 0.08, "RADIATOR_FOULING": 0.03},
    )

    preds = {"FAULT_CLASSIFICATION": pred}
    features = {"engine_speed_rpm": 2400.0, "oil_pressure_bar": 1.4}

    items = collector.collect_from_ai_predictions(preds, features, timestamp=10.0, domain="AERO_PISTON")
    assert len(items) == 1
    assert items[0].target_fault == "FAULT_OIL_PRESS_LOSS"
    assert items[0].source_type == EvidenceSourceType.AI_FAULT_CLASSIFIER
    assert items[0].polarity == EvidencePolarity.SUPPORTING
    assert items[0].confidence == 0.89
    assert items[0].provenance.model_version == "1.0.0"


def test_ai_anomaly_detector_evidence_generation():
    collector = EvidenceCollector()

    pred = PredictionOutput(
        prediction_id="PRED_002",
        task="ANOMALY_DETECTION",
        model_id="IsolationForest_v1",
        model_version="1.0.0",
        timestamp=10.0,
        dataset_domain="AERO_PISTON",
        prediction=1,
        anomaly_score=0.74,
        scores={"anomaly_probability": 0.82},
    )

    preds = {"ANOMALY_DETECTION": pred}
    features = {"engine_speed_rpm": 2400.0}

    items = collector.collect_from_ai_predictions(preds, features, timestamp=10.0, domain="AERO_PISTON")
    assert len(items) == 1
    assert items[0].target_fault == "GENERAL_ANOMALY"
    assert items[0].source_type == EvidenceSourceType.AI_ANOMALY_DETECTOR
    assert items[0].confidence == 0.82
