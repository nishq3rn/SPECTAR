"""
PROJECT SPECTAR - Advanced Tree Ensemble Fault Classifiers
Random Forest and Histogram Gradient Boosted Decision Trees for aero-piston diagnostic inference.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarRandomForestClassifier(SpectarBaseModel):
    """Ensemble of decorrelated decision trees with balanced bootstrapping and feature ranking."""

    def __init__(
        self,
        model_id: str = "SPECTAR_FAULT_RANDOM_FOREST_V1.0",
        feature_names: Optional[List[str]] = None,
        n_estimators: int = 100,
        max_depth: Optional[int] = 12,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Random Forest Fault Classifier",
            task=TaskType.FAULT_CLASSIFICATION,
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
            known_limitations="Ensemble size increases memory footprint on ultra-low-power embedded edge microcontrollers.",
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
        self.feature_importances_: Optional[pd.Series] = None

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarRandomForestClassifier":
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        self.estimator_.fit(X_num, y)
        self.classes_ = self.estimator_.classes_
        self.feature_importances_ = pd.Series(self.estimator_.feature_importances_, index=feats).sort_values(ascending=False)
        self.is_fitted = True
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        return self.estimator_.predict(X_num)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        return self.estimator_.predict_proba(X_num)

    def explain(self, X: pd.DataFrame, sample_idx: int = 0) -> Dict[str, Any]:
        """Provides global and local feature importance drivers."""
        if not self.is_fitted:
            return {"error": "Model is not fitted."}

        row = X[self.metadata.feature_names].iloc[sample_idx]
        probs = self.predict_proba(X.iloc[[sample_idx]])[0]
        top_class_idx = int(np.argmax(probs))
        pred_class = self.classes_[top_class_idx]

        top_feats = self.feature_importances_.head(5)
        contributions = [
            {
                "feature": feat,
                "importance_weight": float(top_feats[feat]),
                "observed_value": float(row[feat]),
            }
            for feat in top_feats.index
        ]

        return {
            "sample_index": sample_idx,
            "predicted_class": str(pred_class),
            "confidence": float(probs[top_class_idx]),
            "feature_contributions": contributions,
            "summary": f"Classified as {pred_class} (confidence {probs[top_class_idx]*100:.1f}%). Primary model feature: {top_feats.index[0]}.",
        }


class SpectarGradientBoostingClassifier(SpectarBaseModel):
    """Histogram Gradient Boosted Decision Tree classifier (LightGBM equivalent in scikit-learn)."""

    def __init__(
        self,
        model_id: str = "SPECTAR_FAULT_GRADIENT_BOOST_V1.0",
        feature_names: Optional[List[str]] = None,
        max_iter: int = 100,
        learning_rate: float = 0.1,
        max_depth: Optional[int] = 8,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Histogram Gradient Boosted Fault Classifier",
            task=TaskType.FAULT_CLASSIFICATION,
            version="1.0.0",
            algorithm="HistGradientBoostingClassifier",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={
                "max_iter": max_iter,
                "learning_rate": learning_rate,
                "max_depth": max_depth,
                "random_seed": random_seed,
            },
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Requires adequate sampling in minority fault classes to avoid boundary degradation.",
        )
        super().__init__(meta)
        self.max_iter = max_iter
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.random_seed = random_seed
        self.estimator_ = HistGradientBoostingClassifier(
            max_iter=self.max_iter,
            learning_rate=self.learning_rate,
            max_depth=self.max_depth,
            random_state=self.random_seed,
            class_weight="balanced",
            early_stopping=True,
            n_iter_no_change=5,
        )
        self.classes_: np.ndarray = np.array([])

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarGradientBoostingClassifier":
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
