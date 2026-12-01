"""
PROJECT SPECTAR - Supervised Sensor Disambiguation Classifier
Classifies operational state into NOMINAL, PHYSICAL_PLANT_FAULT, or SENSOR_FAULT.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarSensorDisambiguationClassifier(SpectarBaseModel):
    """Supervised classifier trained on Task 3 to distinguish plant from transducer failures."""

    def __init__(
        self,
        model_id: str = "SPECTAR_SENSOR_DISAMBIGUATION_RF_V1.0",
        feature_names: Optional[List[str]] = None,
        n_estimators: int = 100,
        max_depth: Optional[int] = 10,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Sensor vs Plant Disambiguation Classifier",
            task=TaskType.SENSOR_FAULT_DETECTION,
            version="1.0.0",
            algorithm="RandomForestClassifier",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={
                "n_estimators": n_estimators,
                "max_depth": max_depth,
                "random_seed": random_seed,
            },
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Requires presence of multi-channel observer residuals and cross-sensor ratios.",
        )
        super().__init__(meta)
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_seed = random_seed
        self.estimator_ = RandomForestClassifier(
            n_estimators=self.n_estimators,
            max_depth=self.max_depth,
            class_weight="balanced",
            random_state=self.random_seed,
            n_jobs=-1,
        )
        self.classes_: np.ndarray = np.array([])

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarSensorDisambiguationClassifier":
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        self.estimator_.fit(X_num, y)
        self.classes_ = self.estimator_.classes_
        self.is_fitted = True
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        return self.estimator_.predict(X_num)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        return self.estimator_.predict_proba(X_num)
