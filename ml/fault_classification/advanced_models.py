"""
PROJECT SPECTAR - Multi-Layer Perceptron Neural Fault Classifier
Deep feed-forward neural network for non-linear multi-sensor diagnostic classification.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarMLPClassifier(SpectarBaseModel):
    """Multi-layer Perceptron (128 -> 64 -> 32 -> classes) with Adam optimization."""

    def __init__(
        self,
        model_id: str = "SPECTAR_FAULT_MLP_NEURAL_V1.0",
        feature_names: Optional[List[str]] = None,
        hidden_layer_sizes: tuple = (128, 64, 32),
        max_iter: int = 150,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Multi-Layer Perceptron Neural Fault Classifier",
            task=TaskType.FAULT_CLASSIFICATION,
            version="1.0.0",
            algorithm="MLPClassifier",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={
                "hidden_layer_sizes": hidden_layer_sizes,
                "max_iter": max_iter,
                "random_seed": random_seed,
            },
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Requires numerical scaling; higher compute latency than shallow decision trees during inference.",
        )
        super().__init__(meta)
        self.hidden_layer_sizes = hidden_layer_sizes
        self.max_iter = max_iter
        self.random_seed = random_seed
        self.scaler_ = StandardScaler()
        self.estimator_ = MLPClassifier(
            hidden_layer_sizes=self.hidden_layer_sizes,
            activation="relu",
            solver="adam",
            max_iter=self.max_iter,
            random_state=self.random_seed,
            early_stopping=True,
            n_iter_no_change=8,
        )
        self.classes_: np.ndarray = np.array([])

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarMLPClassifier":
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.fit_transform(X_num)

        self.estimator_.fit(X_scaled, y)
        self.classes_ = self.estimator_.classes_
        self.is_fitted = True
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        return self.estimator_.predict(X_scaled)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        return self.estimator_.predict_proba(X_scaled)
