"""
PROJECT SPECTAR - Isolation Forest Anomaly Detector
Tree-based partition ensemble for detecting multidimensional out-of-family flight behavior.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarIsolationForest(SpectarBaseModel):
    """Ensemble of isolation trees identifying anomalies via partition path length."""

    def __init__(
        self,
        model_id: str = "SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0",
        feature_names: Optional[List[str]] = None,
        n_estimators: int = 100,
        contamination: float = 0.03,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Isolation Forest Anomaly Detector",
            task=TaskType.ANOMALY_DETECTION,
            version="1.0.0",
            algorithm="IsolationForest",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={
                "n_estimators": n_estimators,
                "contamination": contamination,
                "random_seed": random_seed,
            },
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Subsampling can dilute subtle localized multi-cylinder thermal gradient drifts.",
        )
        super().__init__(meta)
        self.n_estimators = n_estimators
        self.contamination = contamination
        self.random_seed = random_seed
        self.estimator_ = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=self.random_seed,
            n_jobs=-1,
        )
        self.threshold_: float = 0.0
        self.feature_means_: Optional[pd.Series] = None
        self.feature_stds_: Optional[pd.Series] = None

    def fit(
        self,
        X: pd.DataFrame,
        y: Optional[Union[pd.Series, np.ndarray]] = None,
        groups: Optional[pd.Series] = None,
    ) -> "SpectarIsolationForest":
        """Fits isolation forest on nominal training features."""
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        self.feature_means_ = X_num.mean()
        self.feature_stds_ = X_num.std().clip(lower=1e-6)

        self.estimator_.fit(X_num)
        self.threshold_ = float(self.estimator_.offset_)
        self.is_fitted = True
        return self

    def decision_function(self, X: pd.DataFrame) -> np.ndarray:
        """Returns raw decision score (negative = anomalous, positive = nominal)."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        return self.estimator_.decision_function(X_num)

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Returns normalized anomaly score in [0, 100] (higher = more anomalous)."""
        raw_scores = self.decision_function(X)
        # Decision function is roughly in [-0.5, 0.5]; offset_ is around 0.0
        # Invert: score > 0 -> nominal, score < 0 -> anomalous
        normalized = 50.0 - (raw_scores * 100.0)
        return np.clip(normalized, 0.0, 100.0)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Binary anomaly prediction: 1 = anomaly, 0 = nominal."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        preds = self.estimator_.predict(X_num)
        # Sklearn returns -1 for anomaly, 1 for inlier
        return (preds == -1).astype(int)

    def explain(self, X: pd.DataFrame, sample_idx: int = 0) -> Dict[str, Any]:
        """Identifies top contributing features via normalized distance from nominal centroid."""
        if not self.is_fitted:
            return {"error": "Model is not fitted."}

        row = X[self.metadata.feature_names].iloc[sample_idx]
        z_scores = ((row - self.feature_means_) / self.feature_stds_).abs()
        top_feats = z_scores.sort_values(ascending=False).head(5)

        contributions = [
            {
                "feature": feat,
                "observed_value": float(row[feat]),
                "nominal_mean": float(self.feature_means_[feat]),
                "z_deviation": float(top_feats[feat]),
            }
            for feat in top_feats.index
        ]

        score = float(self.anomaly_score(X.iloc[[sample_idx]])[0])
        is_anom = bool(self.predict(X.iloc[[sample_idx]])[0])

        return {
            "sample_index": sample_idx,
            "anomaly_score": score,
            "is_anomaly": is_anom,
            "threshold": self.threshold_,
            "feature_contributions": contributions,
            "summary": f"Isolation Forest score {score:.1f}/100. Driver: {top_feats.index[0]} (deviation {top_feats.iloc[0]:.2f} sigma).",
        }
