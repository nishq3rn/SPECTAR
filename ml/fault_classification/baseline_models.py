"""
PROJECT SPECTAR - Baseline Fault Classification Models
Interpretable Logistic Regression and Shallow Decision Tree baselines.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.preprocessing import StandardScaler

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarLogisticRegression(SpectarBaseModel):
    """Multinomial Logistic Regression baseline with balanced class weights."""

    def __init__(
        self,
        model_id: str = "SPECTAR_FAULT_LOGISTIC_REG_V1.0",
        feature_names: Optional[List[str]] = None,
        C: float = 1.0,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Multinomial Logistic Regression Baseline",
            task=TaskType.FAULT_CLASSIFICATION,
            version="1.0.0",
            algorithm="LogisticRegression",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={"C": C, "random_seed": random_seed},
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Assumes linear decision boundaries; may underfit complex cross-sensor thermal interactions.",
        )
        super().__init__(meta)
        self.C = C
        self.random_seed = random_seed
        self.scaler_ = StandardScaler()
        self.estimator_ = LogisticRegression(
            C=self.C,
            class_weight="balanced",
            max_iter=500,
            random_state=self.random_seed,
        )
        self.classes_: np.ndarray = np.array([])

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarLogisticRegression":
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


class SpectarDecisionTree(SpectarBaseModel):
    """Shallow, human-interpretable Decision Tree baseline (FTA emulation)."""

    def __init__(
        self,
        model_id: str = "SPECTAR_FAULT_DECISION_TREE_V1.0",
        feature_names: Optional[List[str]] = None,
        max_depth: int = 6,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Interpretable Decision Tree Classifier",
            task=TaskType.FAULT_CLASSIFICATION,
            version="1.0.0",
            algorithm="DecisionTreeClassifier",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={"max_depth": max_depth, "random_seed": random_seed},
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Single decision trees exhibit high variance and axis-aligned split limitations.",
        )
        super().__init__(meta)
        self.max_depth = max_depth
        self.random_seed = random_seed
        self.estimator_ = DecisionTreeClassifier(
            max_depth=self.max_depth,
            class_weight="balanced",
            random_state=self.random_seed,
        )
        self.classes_: np.ndarray = np.array([])

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarDecisionTree":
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
