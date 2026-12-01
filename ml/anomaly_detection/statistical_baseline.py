"""
PROJECT SPECTAR - Statistical Baseline Anomaly Detector
Computes robust Z-score and Mahalanobis-equivalent normalized deviation metrics.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class StatisticalZScoreAnomalyDetector(SpectarBaseModel):
    """Computes normalized Euclidean/Mahalanobis multi-channel deviation from nominal baseline."""

    def __init__(
        self,
        model_id: str = "SPECTAR_ANOMALY_STAT_BASELINE_V1.0",
        feature_names: Optional[List[str]] = None,
        target_far: float = 0.02,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Statistical Robust Z-Score Baseline Detector",
            task=TaskType.ANOMALY_DETECTION,
            version="1.0.0",
            algorithm="StatisticalRobustZScore",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={"target_far": target_far},
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Assumes unimodal Gaussian feature distributions; less sensitive to complex non-linear couplings.",
        )
        super().__init__(meta)
        self.target_far = target_far
        self.means_: Optional[pd.Series] = None
        self.stds_: Optional[pd.Series] = None
        self.threshold_: float = 3.0

    def fit(
        self,
        X: pd.DataFrame,
        y: Optional[Union[pd.Series, np.ndarray]] = None,
        groups: Optional[pd.Series] = None,
    ) -> "StatisticalZScoreAnomalyDetector":
        """Calculates channel means and standard deviations on nominal training data."""
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number])
        self.means_ = X_num.mean()
        self.stds_ = X_num.std().clip(lower=1e-6)

        # Calibrate threshold to target FAR on training/val data
        scores = self._compute_scores(X_num)
        self.threshold_ = float(np.percentile(scores, (1.0 - self.target_far) * 100.0))
        self.is_fitted = True
        return self

    def _compute_scores(self, X: pd.DataFrame) -> np.ndarray:
        """Computes mean squared normalized deviation across channels."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number])
        z = (X_num - self.means_) / self.stds_
        # Mean squared Z-score across features
        d2 = (z ** 2).mean(axis=1).values
        return d2

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Returns normalized score in [0, 100]."""
        raw = self._compute_scores(X)
        # Scale such that threshold_ maps to 50.0
        normalized = (raw / max(self.threshold_, 1e-6)) * 50.0
        return np.clip(normalized, 0.0, 100.0)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Binary anomaly prediction: 1 = anomaly, 0 = nominal."""
        scores = self._compute_scores(X)
        return (scores > self.threshold_).astype(int)

    def explain(self, X: pd.DataFrame, sample_idx: int = 0) -> Dict[str, Any]:
        """Identifies top deviating channels for a specific observation."""
        if not self.is_fitted:
            return {"error": "Model is not fitted."}

        row = X[self.metadata.feature_names].iloc[sample_idx]
        z_scores = ((row - self.means_) / self.stds_).abs()
        top_feats = z_scores.sort_values(ascending=False).head(5)

        contributions = [
            {
                "feature": feat,
                "observed_value": float(row[feat]),
                "nominal_mean": float(self.means_[feat]),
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
            "summary": f"Top deviating channel: {top_feats.index[0]} (|z| = {top_feats.iloc[0]:.2f}).",
        }
