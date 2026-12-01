"""
PROJECT SPECTAR - Deep Vectorized Bottleneck Autoencoder
Reconstruction-based neural anomaly detector with per-channel reconstruction error attribution.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarVectorizedAutoencoder(SpectarBaseModel):
    """
    Symmetric bottleneck autoencoder (D -> 32 -> 8 -> 32 -> D).
    Calculates reconstruction error vector and per-channel contribution.
    """

    def __init__(
        self,
        model_id: str = "SPECTAR_ANOMALY_AUTOENCODER_V1.0",
        feature_names: Optional[List[str]] = None,
        hidden_layer_sizes: tuple = (32, 8, 32),
        max_iter: int = 60,
        random_seed: int = 42,
        dataset_id: str = "synthetic_ae330",
        domain: DomainType = DomainType.AERO_PISTON,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Deep Vectorized Bottleneck Autoencoder",
            task=TaskType.ANOMALY_DETECTION,
            version="1.0.0",
            algorithm="BottleneckAutoencoderMLP",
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
            known_limitations="Requires adequate nominal flight profile representation across all flight phases.",
        )
        super().__init__(meta)
        self.hidden_layer_sizes = hidden_layer_sizes
        self.max_iter = max_iter
        self.random_seed = random_seed
        self.scaler_ = StandardScaler()
        self.net_ = MLPRegressor(
            hidden_layer_sizes=self.hidden_layer_sizes,
            activation="relu",
            solver="adam",
            max_iter=self.max_iter,
            random_state=self.random_seed,
            early_stopping=True,
            n_iter_no_change=5,
        )
        self.threshold_: float = 1.0

    def fit(
        self,
        X: pd.DataFrame,
        y: Optional[Union[pd.Series, np.ndarray]] = None,
        groups: Optional[pd.Series] = None,
    ) -> "SpectarVectorizedAutoencoder":
        """Trains autoencoder to reconstruct nominal training features."""
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.fit_transform(X_num)

        # Target is identical to input: reconstruction learning
        self.net_.fit(X_scaled, X_scaled)

        # Calibrate threshold to 97.5th percentile on training fold
        recon = self.net_.predict(X_scaled)
        errors = np.mean((X_scaled - recon) ** 2, axis=1)
        self.threshold_ = float(np.percentile(errors, 97.5))
        self.is_fitted = True
        return self

    def _compute_reconstruction(self, X: pd.DataFrame) -> tuple:
        """Returns scaled inputs, reconstructed outputs, and sample errors."""
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        recon_scaled = self.net_.predict(X_scaled)
        # Per-sample mean squared error
        sample_errors = np.mean((X_scaled - recon_scaled) ** 2, axis=1)
        # Channel-wise squared errors
        channel_errors = (X_scaled - recon_scaled) ** 2
        return X_scaled, recon_scaled, sample_errors, channel_errors

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Returns normalized anomaly score in [0, 100]."""
        _, _, sample_errors, _ = self._compute_reconstruction(X)
        normalized = (sample_errors / max(self.threshold_, 1e-6)) * 50.0
        return np.clip(normalized, 0.0, 100.0)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Binary prediction: 1 = anomaly, 0 = nominal."""
        _, _, sample_errors, _ = self._compute_reconstruction(X)
        return (sample_errors > self.threshold_).astype(int)

    def explain(self, X: pd.DataFrame, sample_idx: int = 0) -> Dict[str, Any]:
        """Provides local explanation by ranking features by squared reconstruction error."""
        if not self.is_fitted:
            return {"error": "Model is not fitted."}

        _, _, sample_errors, channel_errors = self._compute_reconstruction(X.iloc[[sample_idx]])
        err_row = channel_errors[0]
        feats = self.metadata.feature_names

        top_indices = np.argsort(err_row)[::-1][:5]
        contributions = [
            {
                "feature": feats[idx],
                "observed_value": float(X[feats[idx]].iloc[sample_idx]),
                "squared_reconstruction_error": float(err_row[idx]),
            }
            for idx in top_indices
        ]

        score = float(self.anomaly_score(X.iloc[[sample_idx]])[0])
        is_anom = bool(self.predict(X.iloc[[sample_idx]])[0])

        return {
            "sample_index": sample_idx,
            "anomaly_score": score,
            "is_anomaly": is_anom,
            "threshold": self.threshold_,
            "feature_contributions": contributions,
            "summary": f"Autoencoder reconstruction anomaly {score:.1f}/100. Primary reconstruction discrepancy: {feats[top_indices[0]]} (error {err_row[top_indices[0]]:.3f}).",
        }
