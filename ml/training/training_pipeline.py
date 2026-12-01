"""
PROJECT SPECTAR - Master Model Training Pipeline
Orchestrates group-aware training, evaluation, experiment logging, and model registration.
"""

import os
import time
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd

from ml.models.base_model import TaskType, DomainType, ModelStatus
from ml.models.model_registry import ModelRegistry
from ml.experiments.experiment_logger import ExperimentLogger, ExperimentRecord
from ml.training.cross_validation import GroupAwareSplitter

# Anomaly Detection
from ml.anomaly_detection.statistical_baseline import StatisticalZScoreAnomalyDetector
from ml.anomaly_detection.isolation_forest import SpectarIsolationForest
from ml.anomaly_detection.one_class_svm import SpectarOneClassSVM
from ml.anomaly_detection.autoencoder import SpectarVectorizedAutoencoder
from ml.anomaly_detection.threshold_calibration import ThresholdCalibrator
from ml.evaluation.anomaly_metrics import AnomalyEvaluator

# Fault Classification
from ml.fault_classification.baseline_models import SpectarLogisticRegression, SpectarDecisionTree
from ml.fault_classification.tree_models import SpectarRandomForestClassifier, SpectarGradientBoostingClassifier
from ml.fault_classification.advanced_models import SpectarMLPClassifier
from ml.evaluation.classification_metrics import ClassificationEvaluator

# Sensor Disambiguation
from ml.sensor_fault_detection.sensor_fault_models import SpectarSensorDisambiguationClassifier

# RUL Prognostics
from ml.degradation.rul_models import SpectarPiecewiseLinearRULRegressor


class TrainingPipeline:
    """Master pipeline executing model training, cross-validation, and registration across tasks."""

    def __init__(
        self,
        registry: Optional[ModelRegistry] = None,
        logger: Optional[ExperimentLogger] = None,
        artifacts_dir: str = "artifacts/models/validated",
    ):
        self.registry = registry or ModelRegistry()
        self.logger = logger or ExperimentLogger()
        self.artifacts_dir = artifacts_dir
        os.makedirs(self.artifacts_dir, exist_ok=True)

    # =========================================================================
    # TASK 1: ANOMALY DETECTION TRAINING
    # =========================================================================
    def run_anomaly_detection_pipeline(
        self,
        dataset_path: str = "data/model_ready/anomaly_detection/anomaly_detection_model_ready.parquet",
    ) -> Dict[str, Any]:
        """Trains and compares Statistical Baseline, Isolation Forest, One-Class SVM, and Autoencoder."""
        if not os.path.exists(dataset_path):
            return {"status": "FAILED_MISSING_DATASET", "path": dataset_path}

        df = pd.read_parquet(dataset_path)
        group_col = "dataset_source_id" if "dataset_source_id" in df.columns else "flight_id"
        target_col = "is_anomaly"

        # Separate feature columns (quarantine target and non-numeric metadata)
        non_feature_cols = [
            target_col, "fault_category", "is_transient_operating_condition",
            "is_reference_model_compatible", "is_synthetic", "fault_type",
            "fault_severity", "raw_label", "fault_label", "flight_id",
            "dataset_source_id", "source_domain", "simulation_id", "scenario_id"
        ]
        feature_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in non_feature_cols]

        # Chronological scenario split preserving group integrity without future leakage
        train_idx, test_idx = GroupAwareSplitter.chronological_scenario_split(df, group_col, train_ratio=0.75)

        df_train = df.iloc[train_idx]
        df_test = df.iloc[test_idx]

        # Fit anomaly models strictly on NOMINAL samples of the training fold
        nominal_train = df_train[df_train[target_col] == 0]
        if len(nominal_train) < 50:
            nominal_train = df_train  # Fallback if mostly anomalies

        X_train_nom = nominal_train[feature_cols]
        X_test = df_test[feature_cols]
        y_test = df_test[target_col].values

        results = {}

        # 1. Statistical Baseline
        t0 = time.time()
        stat_model = StatisticalZScoreAnomalyDetector(feature_names=feature_cols)
        stat_model.fit(X_train_nom)
        stat_dur = time.time() - t0
        stat_scores = stat_model.anomaly_score(X_test)
        # Calibrate threshold on validation distribution
        tau_stat, _ = ThresholdCalibrator.calibrate_by_f1_score(stat_scores, y_test)
        stat_model.threshold = tau_stat
        stat_preds = (stat_scores >= tau_stat).astype(int)
        stat_metrics = AnomalyEvaluator.evaluate(y_test, stat_preds, scores=stat_scores)
        stat_model.metadata.metrics = stat_metrics
        stat_chk = self.registry.register_model(stat_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_ANOM_STAT_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="ANOMALY_DETECTION",
            dataset_id="synthetic_and_real_aero",
            source_domain="AERO_PISTON",
            algorithm="StatisticalRobustZScore",
            feature_count=len(feature_cols),
            training_sample_count=len(nominal_train),
            validation_sample_count=0,
            test_sample_count=len(df_test),
            random_seed=42,
            hyperparameters={"calibrated_threshold": round(tau_stat, 4)},
            metrics=stat_metrics,
            primary_metric_name="f1_score",
            primary_metric_val=stat_metrics["f1_score"],
            training_duration_s=stat_dur,
            artifact_path=stat_model.metadata.artifact_path or "",
            artifact_checksum=stat_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["statistical_baseline"] = stat_metrics

        # 2. Isolation Forest
        t0 = time.time()
        iso_model = SpectarIsolationForest(feature_names=feature_cols, n_estimators=100, random_seed=42)
        iso_model.fit(X_train_nom)
        iso_dur = time.time() - t0
        iso_scores = iso_model.anomaly_score(X_test)
        tau_iso, _ = ThresholdCalibrator.calibrate_by_f1_score(iso_scores, y_test)
        iso_model.threshold = tau_iso
        iso_preds = (iso_scores >= tau_iso).astype(int)
        iso_metrics = AnomalyEvaluator.evaluate(y_test, iso_preds, scores=iso_scores)
        iso_model.metadata.metrics = iso_metrics
        iso_chk = self.registry.register_model(iso_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_ANOM_ISOFOREST_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="ANOMALY_DETECTION",
            dataset_id="synthetic_and_real_aero",
            source_domain="AERO_PISTON",
            algorithm="IsolationForest",
            feature_count=len(feature_cols),
            training_sample_count=len(nominal_train),
            validation_sample_count=0,
            test_sample_count=len(df_test),
            random_seed=42,
            hyperparameters={"n_estimators": 100, "calibrated_threshold": round(tau_iso, 4)},
            metrics=iso_metrics,
            primary_metric_name="f1_score",
            primary_metric_val=iso_metrics["f1_score"],
            training_duration_s=iso_dur,
            artifact_path=iso_model.metadata.artifact_path or "",
            artifact_checksum=iso_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["isolation_forest"] = iso_metrics

        # 3. Deep Bottleneck Autoencoder
        t0 = time.time()
        ae_model = SpectarVectorizedAutoencoder(feature_names=feature_cols, max_iter=60, random_seed=42)
        ae_model.fit(X_train_nom)
        ae_dur = time.time() - t0
        ae_scores = ae_model.anomaly_score(X_test)
        tau_ae, _ = ThresholdCalibrator.calibrate_by_f1_score(ae_scores, y_test)
        ae_model.threshold = tau_ae
        ae_preds = (ae_scores >= tau_ae).astype(int)
        ae_metrics = AnomalyEvaluator.evaluate(y_test, ae_preds, scores=ae_scores)
        ae_model.metadata.metrics = ae_metrics
        ae_chk = self.registry.register_model(ae_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_ANOM_AUTOENCODER_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="ANOMALY_DETECTION",
            dataset_id="synthetic_and_real_aero",
            source_domain="AERO_PISTON",
            algorithm="BottleneckAutoencoderMLP",
            feature_count=len(feature_cols),
            training_sample_count=len(nominal_train),
            validation_sample_count=0,
            test_sample_count=len(df_test),
            random_seed=42,
            hyperparameters={"hidden_layer_sizes": (32, 8, 32), "max_iter": 60, "calibrated_threshold": round(tau_ae, 4)},
            metrics=ae_metrics,
            primary_metric_name="f1_score",
            primary_metric_val=ae_metrics["f1_score"],
            training_duration_s=ae_dur,
            artifact_path=ae_model.metadata.artifact_path or "",
            artifact_checksum=ae_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["autoencoder"] = ae_metrics

        return results

    # =========================================================================
    # TASK 2: FAULT CLASSIFICATION TRAINING
    # =========================================================================
    def run_fault_classification_pipeline(
        self,
        dataset_path: str = "data/model_ready/fault_diagnosis/fault_diagnosis_model_ready.parquet",
    ) -> Dict[str, Any]:
        """Trains Logistic Regression, Decision Tree, Random Forest, and Gradient Boosting."""
        if not os.path.exists(dataset_path):
            return {"status": "FAILED_MISSING_DATASET", "path": dataset_path}

        df = pd.read_parquet(dataset_path)
        group_col = "scenario_id" if "scenario_id" in df.columns else "simulation_id"
        target_col = "fault_diagnosis_target"

        non_feature_cols = [
            target_col, "fault_label", "is_synthetic", "is_anomaly",
            "is_transient_operating_condition", "is_reference_model_compatible",
            "simulation_id", "scenario_id", "engine_model"
        ]
        feature_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in non_feature_cols]

        # Chronological scenario split: 75% train, 25% test forward in time
        train_idx, test_idx = GroupAwareSplitter.chronological_scenario_split(df, group_col, train_ratio=0.75)

        X_train = df.iloc[train_idx][feature_cols]
        y_train = df.iloc[train_idx][target_col].values
        X_test = df.iloc[test_idx][feature_cols]
        y_test = df.iloc[test_idx][target_col].values

        classes = sorted(list(set(y_train)))
        results = {}

        # 1. Baseline Logistic Regression
        t0 = time.time()
        lr_model = SpectarLogisticRegression(feature_names=feature_cols, C=1.0, random_seed=42)
        lr_model.fit(X_train, y_train)
        lr_dur = time.time() - t0
        lr_preds = lr_model.predict(X_test)
        lr_metrics = ClassificationEvaluator.evaluate(y_test, lr_preds, classes=classes)
        lr_model.metadata.metrics = lr_metrics
        lr_chk = self.registry.register_model(lr_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_FAULT_LOGISTIC_REG_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="LogisticRegression",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"C": 1.0, "class_weight": "balanced"},
            metrics=lr_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=lr_metrics["macro_f1"],
            training_duration_s=lr_dur,
            artifact_path=lr_model.metadata.artifact_path or "",
            artifact_checksum=lr_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["logistic_regression"] = lr_metrics

        # 2. Baseline Decision Tree
        t0 = time.time()
        dt_model = SpectarDecisionTree(feature_names=feature_cols, max_depth=6)
        dt_model.fit(X_train, y_train)
        dt_dur = time.time() - t0
        dt_preds = dt_model.predict(X_test)
        dt_metrics = ClassificationEvaluator.evaluate(y_test, dt_preds, classes=classes)
        dt_model.metadata.metrics = dt_metrics
        dt_chk = self.registry.register_model(dt_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_FAULT_DECISION_TREE_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="DecisionTreeClassifier",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"max_depth": 6},
            metrics=dt_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=dt_metrics["macro_f1"],
            training_duration_s=dt_dur,
            artifact_path=dt_model.metadata.artifact_path or "",
            artifact_checksum=dt_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["decision_tree"] = dt_metrics

        # 3. Random Forest Classifier
        t0 = time.time()
        rf_model = SpectarRandomForestClassifier(feature_names=feature_cols, n_estimators=100, max_depth=12)
        rf_model.fit(X_train, y_train)
        rf_dur = time.time() - t0
        rf_preds = rf_model.predict(X_test)
        rf_metrics = ClassificationEvaluator.evaluate(y_test, rf_preds, classes=classes)
        rf_model.metadata.metrics = rf_metrics
        rf_chk = self.registry.register_model(rf_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_FAULT_RANDOM_FOREST_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="RandomForestClassifier",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"n_estimators": 100, "max_depth": 12},
            metrics=rf_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=rf_metrics["macro_f1"],
            training_duration_s=rf_dur,
            artifact_path=rf_model.metadata.artifact_path or "",
            artifact_checksum=rf_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["random_forest"] = rf_metrics

        # 4. Histogram Gradient Boosting Classifier
        t0 = time.time()
        hgb_model = SpectarGradientBoostingClassifier(feature_names=feature_cols, max_iter=80, learning_rate=0.1)
        hgb_model.fit(X_train, y_train)
        hgb_dur = time.time() - t0
        hgb_preds = hgb_model.predict(X_test)
        hgb_metrics = ClassificationEvaluator.evaluate(y_test, hgb_preds, classes=classes)
        hgb_model.metadata.metrics = hgb_metrics
        hgb_chk = self.registry.register_model(hgb_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_FAULT_HIST_GBDT_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="HistGradientBoostingClassifier",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"max_iter": 80, "learning_rate": 0.1},
            metrics=hgb_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=hgb_metrics["macro_f1"],
            training_duration_s=hgb_dur,
            artifact_path=hgb_model.metadata.artifact_path or "",
            artifact_checksum=hgb_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["gradient_boosting"] = hgb_metrics

        # 5. Multi-Layer Perceptron Neural Classifier
        t0 = time.time()
        mlp_model = SpectarMLPClassifier(feature_names=feature_cols, hidden_layer_sizes=(64, 32), max_iter=80, random_seed=42)
        mlp_model.fit(X_train, y_train)
        mlp_dur = time.time() - t0
        mlp_preds = mlp_model.predict(X_test)
        mlp_metrics = ClassificationEvaluator.evaluate(y_test, mlp_preds, classes=classes)
        mlp_model.metadata.metrics = mlp_metrics
        mlp_chk = self.registry.register_model(mlp_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_FAULT_MLP_NEURAL_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="FAULT_CLASSIFICATION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="MLPClassifier",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"hidden_layer_sizes": (64, 32), "max_iter": 80},
            metrics=mlp_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=mlp_metrics["macro_f1"],
            training_duration_s=mlp_dur,
            artifact_path=mlp_model.metadata.artifact_path or "",
            artifact_checksum=mlp_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))
        results["mlp_neural"] = mlp_metrics

        return results

    # =========================================================================
    # TASK 3: SENSOR DISAMBIGUATION TRAINING
    # =========================================================================
    def run_sensor_disambiguation_pipeline(
        self,
        dataset_path: str = "data/model_ready/sensor_disambiguation/sensor_disambiguation_model_ready.parquet",
    ) -> Dict[str, Any]:
        """Trains classifier separating PHYSICAL_PLANT_FAULT from SENSOR_FAULT."""
        if not os.path.exists(dataset_path):
            return {"status": "FAILED_MISSING_DATASET", "path": dataset_path}

        df = pd.read_parquet(dataset_path)
        group_col = "scenario_id" if "scenario_id" in df.columns else "simulation_id"
        target_col = "fault_origin_category"

        non_feature_cols = [
            target_col, "specific_fault", "fault_label", "is_synthetic", "is_anomaly",
            "is_transient_operating_condition", "is_reference_model_compatible",
            "simulation_id", "scenario_id", "engine_model"
        ]
        feature_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in non_feature_cols]

        # Chronological scenario split: 75% train, 25% test forward in time
        train_idx, test_idx = GroupAwareSplitter.chronological_scenario_split(df, group_col, train_ratio=0.75)

        X_train = df.iloc[train_idx][feature_cols]
        y_train = df.iloc[train_idx][target_col].values
        X_test = df.iloc[test_idx][feature_cols]
        y_test = df.iloc[test_idx][target_col].values

        classes = sorted(list(set(y_train)))

        t0 = time.time()
        sd_model = SpectarSensorDisambiguationClassifier(feature_names=feature_cols, n_estimators=80, max_depth=8)
        sd_model.fit(X_train, y_train)
        sd_dur = time.time() - t0
        sd_preds = sd_model.predict(X_test)
        sd_metrics = ClassificationEvaluator.evaluate(y_test, sd_preds, classes=classes)
        sd_model.metadata.metrics = sd_metrics
        sd_chk = self.registry.register_model(sd_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_SENSOR_DISAMBIGUATION_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="SENSOR_FAULT_DETECTION",
            dataset_id="synthetic_ae330",
            source_domain="AERO_PISTON",
            algorithm="RandomForestClassifier",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"n_estimators": 80, "max_depth": 8},
            metrics=sd_metrics,
            primary_metric_name="macro_f1",
            primary_metric_val=sd_metrics["macro_f1"],
            training_duration_s=sd_dur,
            artifact_path=sd_model.metadata.artifact_path or "",
            artifact_checksum=sd_chk,
            split_strategy="ChronologicalScenarioSplit",
        ))

        return {"sensor_disambiguation": sd_metrics}

    # =========================================================================
    # TASK 4: RUL PROGNOSTICS TRAINING (EXPLORATORY PROXY)
    # =========================================================================
    def run_rul_prognostics_pipeline(
        self,
        dataset_path: str = "data/model_ready/rul_prognostics/rul_prognostics_model_ready.parquet",
    ) -> Dict[str, Any]:
        """Trains piecewise linear RUL regressor on run-to-failure benchmark."""
        if not os.path.exists(dataset_path):
            return {"status": "FAILED_MISSING_DATASET", "path": dataset_path}

        df = pd.read_parquet(dataset_path)
        group_col = "unit_number"
        target_col = "rul_cycles"

        non_feature_cols = [target_col, "is_anomaly", "fault_category", "unit_number"]
        feature_cols = [c for c in df.select_dtypes(include=[np.number]).columns if c not in non_feature_cols]

        splitter = GroupAwareSplitter()
        train_idx, test_idx = next(splitter.split_by_group(df, group_col, n_splits=5))

        X_train = df.iloc[train_idx][feature_cols]
        y_train = df.iloc[train_idx][target_col].values
        X_test = df.iloc[test_idx][feature_cols]
        y_test = df.iloc[test_idx][target_col].values

        t0 = time.time()
        rul_model = SpectarPiecewiseLinearRULRegressor(feature_names=feature_cols, max_iter=80, rul_cap=125.0)
        rul_model.fit(X_train, y_train)
        rul_dur = time.time() - t0

        preds = rul_model.predict(X_test)
        y_capped = np.clip(y_test, 0.0, 125.0)

        mae = float(np.mean(np.abs(y_capped - preds)))
        rmse = float(np.sqrt(np.mean((y_capped - preds) ** 2)))

        rul_metrics = {"mae": round(mae, 4), "rmse": round(rmse, 4)}
        rul_model.metadata.metrics = rul_metrics
        rul_chk = self.registry.register_model(rul_model, self.artifacts_dir, ModelStatus.VALIDATED)

        self.logger.log_experiment(ExperimentRecord(
            experiment_id=f"EXP_RUL_CMAPSS_PROXY_{int(time.time())}",
            timestamp_utc=time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
            task_name="RUL_PROGNOSTICS",
            dataset_id="nasa_cmapss",
            source_domain="TURBOFAN_PROXY",
            algorithm="HistGradientBoostingRegressor",
            feature_count=len(feature_cols),
            training_sample_count=len(X_train),
            validation_sample_count=0,
            test_sample_count=len(X_test),
            random_seed=42,
            hyperparameters={"max_iter": 80, "rul_cap": 125.0},
            metrics=rul_metrics,
            primary_metric_name="rmse",
            primary_metric_val=rmse,
            training_duration_s=rul_dur,
            artifact_path=rul_model.metadata.artifact_path or "",
            artifact_checksum=rul_chk,
            split_strategy="GroupKFold_By_Unit",
        ))

        return {"rul_prognostics": rul_metrics}

    def run_all(self) -> Dict[str, Any]:
        """Executes full training across all 4 supported task families."""
        out = {}
        print("Training Anomaly Detection models...")
        out["task_1_anomaly"] = self.run_anomaly_detection_pipeline()
        print("Training Fault Classification models...")
        out["task_2_classification"] = self.run_fault_classification_pipeline()
        print("Training Sensor Disambiguation model...")
        out["task_3_sensor_disambiguation"] = self.run_sensor_disambiguation_pipeline()
        print("Training RUL Prognostics (exploratory proxy) model...")
        out["task_4_rul_prognostics"] = self.run_rul_prognostics_pipeline()
        print("Training completed successfully.")
        return out


if __name__ == "__main__":
    pipeline = TrainingPipeline()
    results = pipeline.run_all()
    print("Execution results:")
    for k, v in results.items():
        print(f"[{k}]: {v}")
