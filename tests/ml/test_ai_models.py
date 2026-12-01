"""
PROJECT SPECTAR - AI Model & Inference Pipeline Test Suite
Comprehensive unit and integration testing across Phase 6 AI architectures:
Anomaly Detection, Fault Classification, Sensor Disambiguation, Health Assessment,
RUL Prognostics Proxy, Governance, Evaluation, Explainability, and Prediction Service.
"""

import os
import shutil
import tempfile
import numpy as np
import pandas as pd
import pytest

from ml.models.base_model import SpectarBaseModel, ModelMetadata, PredictionOutput, TaskType, DomainType, ModelStatus
from ml.models.model_registry import ModelRegistry
from ml.models.model_loader import ModelLoader
from ml.experiments.experiment_logger import ExperimentLogger, ExperimentRecord
from ml.training.cross_validation import GroupAwareSplitter

# Anomaly Detection
from ml.anomaly_detection.statistical_baseline import StatisticalZScoreAnomalyDetector
from ml.anomaly_detection.isolation_forest import SpectarIsolationForest
from ml.anomaly_detection.autoencoder import SpectarVectorizedAutoencoder
from ml.anomaly_detection.threshold_calibration import ThresholdCalibrator
from ml.anomaly_detection.anomaly_scoring import AnomalyScorer

# Fault Classification
from ml.fault_classification.baseline_models import SpectarLogisticRegression, SpectarDecisionTree
from ml.fault_classification.tree_models import SpectarRandomForestClassifier, SpectarGradientBoostingClassifier
from ml.fault_classification.advanced_models import SpectarMLPClassifier
from ml.fault_classification.class_imbalance import ClassImbalanceHandler

# Sensor Disambiguation
from ml.sensor_fault_detection.rule_based_detector import RuleBasedSensorDetector
from ml.sensor_fault_detection.sensor_diagnostics import SensorDiagnostics
from ml.sensor_fault_detection.sensor_fault_models import SpectarSensorDisambiguationClassifier

# Health Assessment
from ml.health_assessment.health_indicator import CompositeHealthIndexCalculator
from ml.health_assessment.health_validation import HealthValidator

# Degradation & RUL
from ml.degradation.degradation_feasibility import DegradationFeasibilityAuditor
from ml.degradation.rul_models import SpectarPiecewiseLinearRULRegressor

# Evaluation & Robustness
from ml.evaluation.classification_metrics import ClassificationEvaluator
from ml.evaluation.anomaly_metrics import AnomalyEvaluator
from ml.evaluation.error_analysis import ErrorAnalyzer
from ml.evaluation.robustness import RobustnessTester

# Explainability & Inference
from ml.explainability.global_explanations import GlobalExplainer
from ml.explainability.local_explanations import LocalExplainer
from ml.explainability.feature_contributions import EngineeringExplainer
from ml.inference.input_validator import InputValidator
from ml.inference.prediction_service import PredictionService


@pytest.fixture
def synthetic_toy_data():
    """Generates synthetic multi-feature dataframe for fast model testing."""
    np.random.seed(42)
    n = 200
    features = ["engine_rpm", "manifold_pressure_bar", "oil_pressure_bar", "oil_temp_c", "fuel_flow_lph"]
    X = pd.DataFrame(np.random.normal(100.0, 10.0, size=(n, len(features))), columns=features)
    y_class = np.random.choice(["NOMINAL", "CYLINDER_MISFIRE", "OIL_PRESSURE_LOSS"], size=n)
    y_anom = np.random.choice([0, 1], size=n, p=[0.85, 0.15])
    groups = np.repeat([f"FLIGHT_{i}" for i in range(10)], 20)
    X["flight_id"] = groups
    return X, y_class, y_anom, features


# =============================================================================
# 1. ARCHITECTURE & REGISTRY TESTS
# =============================================================================

def test_model_metadata_and_serialization(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data
    dt = SpectarDecisionTree(feature_names=feats, max_depth=3)
    dt.fit(X[feats], y_class)

    with tempfile.TemporaryDirectory() as tmpdir:
        art_path = os.path.join(tmpdir, "test_dt.joblib")
        checksum = dt.save(art_path)
        assert os.path.exists(art_path)
        assert len(checksum) == 64  # SHA-256

        loaded = SpectarDecisionTree.load(art_path)
        assert loaded.metadata.model_id == dt.metadata.model_id
        assert loaded.metadata.checksum_sha256 == checksum
        preds = loaded.predict(X[feats].head(5))
        assert len(preds) == 5


def test_model_registry_and_loader(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data
    dt = SpectarDecisionTree(feature_names=feats, max_depth=3)
    dt.fit(X[feats], y_class)

    with tempfile.TemporaryDirectory() as tmpdir:
        reg_csv = os.path.join(tmpdir, "registry.csv")
        reg_json = os.path.join(tmpdir, "registry.json")
        registry = ModelRegistry(registry_csv=reg_csv, registry_json=reg_json)

        chk = registry.register_model(dt, artifacts_dir=tmpdir, status=ModelStatus.VALIDATED)
        assert os.path.exists(reg_csv)
        assert os.path.exists(reg_json)

        retrieved = registry.get_model(dt.metadata.model_id)
        assert retrieved is not None
        assert retrieved.metadata.model_id == dt.metadata.model_id

        # Verify integrity check passes
        is_valid, msg = ModelLoader.verify_artifact_integrity(dt.metadata.artifact_path, chk)
        assert is_valid is True

        # Test listing by task
        models = registry.list_models(task=TaskType.FAULT_CLASSIFICATION)
        assert len(models) == 1
        assert models[0].model_id == dt.metadata.model_id


def test_experiment_logger():
    with tempfile.TemporaryDirectory() as tmpdir:
        exp_csv = os.path.join(tmpdir, "exp_registry.csv")
        logger = ExperimentLogger(manifest_path=exp_csv)

        rec = ExperimentRecord(
            experiment_id="EXP_TEST_001",
            timestamp_utc="2026-11-17 00:00:00 UTC",
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="RandomForestClassifier",
            feature_count=15,
            training_sample_count=100,
            validation_sample_count=20,
            test_sample_count=30,
            random_seed=42,
            hyperparameters={"n_estimators": 50},
            metrics={"macro_f1": 0.88},
            primary_metric_name="macro_f1",
            primary_metric_val=0.88,
            training_duration_s=1.23,
            artifact_path="artifacts/test.joblib",
            artifact_checksum="abc123",
            split_strategy="GroupKFold",
        )
        logger.log_experiment(rec)
        assert os.path.exists(exp_csv)
        df_exp = logger.get_all_experiments()
        assert len(df_exp) == 1
        assert df_exp.iloc[0]["experiment_id"] == "EXP_TEST_001"


# =============================================================================
# 2. ANOMALY DETECTION TESTS
# =============================================================================

def test_statistical_zscore_anomaly_detector(synthetic_toy_data):
    X, _, _, feats = synthetic_toy_data
    stat = StatisticalZScoreAnomalyDetector(feature_names=feats)
    stat.fit(X[feats])

    scores = stat.anomaly_score(X[feats])
    assert len(scores) == len(X)
    assert np.all(scores >= 0.0) and np.all(scores <= 100.0)

    preds = stat.predict(X[feats])
    assert set(np.unique(preds)).issubset({0, 1})


def test_isolation_forest_anomaly_detector(synthetic_toy_data):
    X, _, _, feats = synthetic_toy_data
    iso = SpectarIsolationForest(feature_names=feats, n_estimators=20, random_seed=42)
    iso.fit(X[feats])

    scores = iso.anomaly_score(X[feats])
    assert len(scores) == len(X)
    assert np.all(scores >= 0.0) and np.all(scores <= 100.0)

    exp = iso.explain(X[feats], sample_idx=0)
    assert "feature_contributions" in exp
    assert len(exp["feature_contributions"]) <= 5


def test_bottleneck_autoencoder_anomaly_detector(synthetic_toy_data):
    X, _, _, feats = synthetic_toy_data
    ae = SpectarVectorizedAutoencoder(feature_names=feats, max_iter=20, random_seed=42)
    ae.fit(X[feats])

    scores = ae.anomaly_score(X[feats])
    assert len(scores) == len(X)
    assert np.all(scores >= 0.0) and np.all(scores <= 100.0)

    exp = ae.explain(X[feats], sample_idx=0)
    assert "feature_contributions" in exp


def test_threshold_calibration():
    scores = np.concatenate([np.random.normal(20, 5, 100), np.random.normal(80, 5, 20)])
    labels = np.array([0] * 100 + [1] * 20)

    # 1. By nominal quantile
    tau_nom = ThresholdCalibrator.calibrate_by_nominal_quantile(scores[:100], target_false_alarm_rate=0.05)
    assert tau_nom > 20.0

    # 2. By F1 score
    tau_f1, best_f1 = ThresholdCalibrator.calibrate_by_f1_score(scores, labels)
    assert tau_f1 > 30.0
    assert best_f1 > 0.80


# =============================================================================
# 3. FAULT CLASSIFICATION TESTS
# =============================================================================

def test_baseline_fault_classifiers(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data

    # Logistic Regression
    lr = SpectarLogisticRegression(feature_names=feats, C=1.0)
    lr.fit(X[feats], y_class)
    lr_preds = lr.predict(X[feats])
    assert len(lr_preds) == len(X)
    lr_probs = lr.predict_proba(X[feats])
    assert lr_probs.shape == (len(X), len(np.unique(y_class)))

    # Decision Tree
    dt = SpectarDecisionTree(feature_names=feats, max_depth=4)
    dt.fit(X[feats], y_class)
    dt_preds = dt.predict(X[feats])
    assert len(dt_preds) == len(X)


def test_tree_ensembles_and_neural_classifiers(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data

    # Random Forest
    rf = SpectarRandomForestClassifier(feature_names=feats, n_estimators=20, max_depth=5)
    rf.fit(X[feats], y_class)
    rf_preds = rf.predict(X[feats])
    assert len(rf_preds) == len(X)

    # HistGradientBoosting
    hgb = SpectarGradientBoostingClassifier(feature_names=feats, max_iter=20)
    hgb.fit(X[feats], y_class)
    hgb_preds = hgb.predict(X[feats])
    assert len(hgb_preds) == len(X)

    # MLP Neural
    mlp = SpectarMLPClassifier(feature_names=feats, hidden_layer_sizes=(16, 8), max_iter=20)
    mlp.fit(X[feats], y_class)
    mlp_preds = mlp.predict(X[feats])
    assert len(mlp_preds) == len(X)


def test_class_imbalance_handler():
    y = np.array(["A"] * 80 + ["B"] * 15 + ["C"] * 5)
    weights = ClassImbalanceHandler.compute_balanced_weights(y)
    assert weights["C"] > weights["B"] > weights["A"]

    sample_weights = ClassImbalanceHandler.compute_sample_weights(y)
    assert len(sample_weights) == len(y)
    assert sample_weights[-1] > sample_weights[0]


# =============================================================================
# 4. SENSOR DISAMBIGUATION & HEALTH ASSESSMENT
# =============================================================================

def test_sensor_disambiguation_classifier(synthetic_toy_data):
    X, _, _, feats = synthetic_toy_data
    y_origin = np.random.choice(["NOMINAL", "PHYSICAL_PLANT_FAULT", "SENSOR_FAULT"], size=len(X))

    sd = SpectarSensorDisambiguationClassifier(feature_names=feats, n_estimators=20, max_depth=4)
    sd.fit(X[feats], y_origin)
    preds = sd.predict(X[feats])
    assert len(preds) == len(X)
    assert set(np.unique(preds)).issubset({"NOMINAL", "PHYSICAL_PLANT_FAULT", "SENSOR_FAULT"})


def test_rule_based_sensor_detector():
    # Normal check
    faults_norm = RuleBasedSensorDetector.screen_telemetry_packet({"engine_speed_rpm": 2300.0, "oil_pressure_bar": 4.5})
    assert len(faults_norm) == 0

    # Out of bounds check
    faults_high = RuleBasedSensorDetector.screen_telemetry_packet({"engine_speed_rpm": 7500.0})
    assert len(faults_high) > 0
    assert faults_high[0]["fault_type"] == "OUT_OF_BOUNDS"


def test_sensor_diagnostics_parity():
    # Asymmetric single thermocouple drift -> SENSOR_FAULT
    diag_res = SensorDiagnostics.evaluate_multi_cylinder_parity(
        [650.0, 652.0, 649.0, 780.0], coolant_temp=85.0, ambient_temp=20.0
    )
    assert diag_res["suspected_origin"] == SensorDiagnostics.ORIGIN_SENSOR_FAULT
    assert diag_res["faulty_channel_index"] == 3


def test_composite_health_index_calculator():
    calc = CompositeHealthIndexCalculator()

    # Nominal engine state
    nom_tel = {
        "oil_pressure_bar": 4.5,
        "oil_temperature_c": 90.0,
        "coolant_temperature_c": 85.0,
        "cylinder_head_temperature_c": 150.0,
        "exhaust_gas_temperature_c": 720.0,
        "engine_rpm": 2300.0,
    }
    nom_health = calc.calculate_health_index(nom_tel)
    assert nom_health["composite_health_index"] >= 90.0
    assert nom_health["health_status"] == "OPTIMAL"

    # Degraded engine state (thermal and oil pressure breakdown)
    deg_tel = {
        "oil_pressure_bar": 1.0,
        "oil_temperature_c": 140.0,
        "coolant_temperature_c": 120.0,
        "cylinder_head_temperature_c": 240.0,
        "exhaust_gas_temperature_c": 900.0,
        "engine_rpm": 2300.0,
    }
    deg_health = calc.calculate_health_index(deg_tel)
    assert deg_health["composite_health_index"] <= 60.0
    assert deg_health["health_status"] in ["CAUTION", "CRITICAL_ACTION_REQUIRED"]


# =============================================================================
# 5. RUL & DEGRADATION FEASIBILITY TESTS
# =============================================================================

def test_degradation_feasibility_auditor():
    audit = DegradationFeasibilityAuditor.get_feasibility_report()
    assert audit["overall_status"] == "EXPLORATORY_PROXY_ONLY"
    assert "findings" in audit
    assert len(audit["required_evidence_for_target_engine"]) >= 3


def test_piecewise_linear_rul_regressor():
    n = 100
    feats = ["sensor_1", "sensor_2", "sensor_3"]
    X = pd.DataFrame(np.random.normal(0, 1, (n, len(feats))), columns=feats)
    y = np.linspace(150, 0, n)  # Run to failure

    reg = SpectarPiecewiseLinearRULRegressor(feature_names=feats, max_iter=20, rul_cap=125.0)
    reg.fit(X, y)
    preds = reg.predict(X)
    assert len(preds) == n
    assert np.all(preds <= 125.0 + 1e-3)
    assert np.all(preds >= 0.0 - 1e-3)


# =============================================================================
# 6. EVALUATION, ROBUSTNESS & EXPLAINABILITY
# =============================================================================

def test_classification_and_anomaly_metrics():
    y_true = np.array([0, 1, 2, 0, 1, 2])
    y_pred = np.array([0, 1, 1, 0, 1, 2])
    m_cls = ClassificationEvaluator.evaluate(y_true, y_pred, classes=[0, 1, 2])
    assert "macro_f1" in m_cls
    assert round(m_cls["accuracy"], 4) == round(5.0 / 6.0, 4)

    y_anom_true = np.array([0, 0, 1, 1])
    y_anom_pred = np.array([0, 0, 1, 0])
    m_anom = AnomalyEvaluator.evaluate(y_anom_true, y_anom_pred)
    assert "f1_score" in m_anom
    assert m_anom["precision"] == 1.0


def test_robustness_noise_stress_testing(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data
    rf = SpectarRandomForestClassifier(feature_names=feats, n_estimators=20, max_depth=4)
    rf.fit(X[feats], y_class)

    res = RobustnessTester.evaluate_noise_robustness(rf, X[feats], y_class, noise_levels=[0.01, 0.05])
    assert "clean_macro_f1" in res
    assert len(res["perturbation_evaluations"]) == 2
    assert res["perturbation_evaluations"][0]["f1_retention_pct"] > 50.0


def test_explainability_suite(synthetic_toy_data):
    X, y_class, _, feats = synthetic_toy_data
    rf = SpectarRandomForestClassifier(feature_names=feats, n_estimators=20, max_depth=4)
    rf.fit(X[feats], y_class)

    # Global tree importance
    importances = GlobalExplainer.get_tree_feature_importances(rf, top_k=3)
    assert len(importances) == 3
    assert "feature" in importances[0] and "importance" in importances[0]

    # Local sample explainability
    sample_df = X[feats].iloc[[0]]
    local_exp = LocalExplainer.explain_sample(rf, sample_df, top_k=3)
    assert "sample_index" in local_exp

    # Natural narrative synthesis
    narrative = EngineeringExplainer.synthesize_explanation(
        "FAULT_CLASSIFICATION", "OIL_PRESSURE_LOSS", [{"feature": "oil_pressure_bar", "observed": 0.8}], confidence=0.92
    )
    assert "OIL_PRESSURE_LOSS" in narrative
    assert "92.0%" in narrative


# =============================================================================
# 7. INFERENCE GATEWAY & END-TO-END CONTRACTS
# =============================================================================

def test_input_validator_domain_firewall():
    # Whitelisted aero-piston domain
    is_valid, _, _, is_ood, err = InputValidator.validate_input(
        {"engine_speed_rpm": 2300.0, "oil_pressure_bar": 4.5},
        expected_features=["engine_speed_rpm", "oil_pressure_bar"],
        domain="AERO_PISTON",
    )
    assert is_valid is True
    assert is_ood is False

    # Out-of-domain rejection
    is_valid_ood, _, _, is_ood_marine, _ = InputValidator.validate_input(
        {"engine_speed_rpm": 2300.0},
        expected_features=["engine_speed_rpm"],
        domain="MARINE_DIESEL_SUBSEA",
    )
    assert is_ood_marine is True

    # Missing essential channel rejection
    is_valid_missing, _, _, _, err_msg = InputValidator.validate_input(
        {"oil_pressure_bar": 4.5},  # Missing engine_speed_rpm
        expected_features=["oil_pressure_bar"],
        domain="AERO_PISTON",
    )
    assert is_valid_missing is False
    assert "engine_speed_rpm" in err_msg


def test_prediction_service_end_to_end():
    registry = ModelRegistry()
    service = PredictionService(registry=registry)

    # Test Fault Classification prediction with valid registered model
    sample_tel = {
        "engine_speed_rpm": 2300.0,
        "manifold_pressure_bar": 1.2,
        "oil_pressure_bar": 4.5,
        "oil_temperature_c": 90.0,
    }

    out = service.predict(
        task_id="FAULT_CLASSIFICATION",
        telemetry=sample_tel,
        model_id="SPECTAR_FAULT_RANDOM_FOREST_V1.0",
        domain="AERO_PISTON",
    )

    assert isinstance(out, PredictionOutput)
    assert out.prediction is not None
    assert out.confidence_status in ["HIGH", "MEDIUM", "LOW"]
    assert out.out_of_domain is False
    assert len(out.explanation) > 0


def test_phase_6_manifests_integrity():
    """Verifies that all Phase 6 manifest files exist and contain non-trivial data."""
    required_manifests = [
        "data/manifests/ai_task_feasibility_matrix.csv",
        "data/manifests/model_registry.csv",
        "data/manifests/model_registry.json",
        "data/manifests/experiment_registry.csv",
    ]
    for m in required_manifests:
        assert os.path.exists(m), f"Missing manifest: {m}"
        df = pd.read_csv(m) if m.endswith(".csv") else pd.read_json(m)
        assert len(df) > 0, f"Manifest is empty: {m}"
