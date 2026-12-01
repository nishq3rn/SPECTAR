"""
PROJECT SPECTAR - One-Class SVM Anomaly Detector
Margin-based kernel estimator enclosing nominal engine operational envelopes.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarOneClassSVM(SpectarBaseModel):
    """Fits non-linear RBF boundary tightly bounding nominal operational envelope."""

    def __init__(
        self,
        model_id: str = "SPECTAR_ANOMALY_ONE_CLASS_SVM_V1.0",
        feature_names: Optional[List[str]] = None,
        kernel: str = "rbf",
        nu: float = 0.05,
        gamma: str = "scale",
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="One-Class SVM Anomaly Detector",
            task=TaskType.ANOMALY_DETECTION,
            version="1.0.0",
            algorithm="OneClassSVM",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={"kernel": kernel, "nu": nu, "gamma": gamma},
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="High O(N^3) training complexity on very large flight histories; requires input standardization.",
        )
        super().__init__(meta)
        self.kernel = kernel
        self.nu = nu
        self.gamma = gamma
        self.scaler_ = StandardScaler()
        self.estimator_ = OneClassSVM(kernel=self.kernel, nu=self.nu, gamma=self.gamma)
        self.threshold_: float = 0.0

    def fit(
        self,
        X: pd.DataFrame,
        y: Optional[Union[pd.Series, np.ndarray]] = None,
        groups: Optional[pd.Series] = None,
    ) -> "SpectarOneClassSVM":
        """Fits scaled One-Class SVM on nominal training data."""
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        # Cap samples to 5,000 for SVM tractability if dataset is massive
        if len(X_num) > 5000:
            X_train = X_num.sample(n=5000, random_state=42)
        else:
            X_train = X_num

        X_scaled = self.scaler_.fit_transform(X_train)
        self.estimator_.fit(X_scaled)
        self.threshold_ = float(self.estimator_.offset_)
        self.is_fitted = True
        return self

    def decision_function(self, X: pd.DataFrame) -> np.ndarray:
        """Returns signed distance to separating hyperplane."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        return self.estimator_.decision_function(X_scaled)

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Returns normalized anomaly score in [0, 100]."""
        raw = self.decision_function(X)
        normalized = 50.0 - (raw * 25.0)
        return np.clip(normalized, 0.0, 100.0)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Binary prediction: 1 = anomaly, 0 = nominal."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        preds = self.estimator_.predict(X_scaled)
        return (preds == -1).astype(int)
