"""
PROJECT SPECTAR - Piecewise Linear RUL Regressor
Estimates remaining useful cycles using gradient boosted trees on run-to-failure benchmark data.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler

from ml.models.base_model import SpectarBaseModel, ModelMetadata, TaskType, DomainType, ModelStatus


class SpectarPiecewiseLinearRULRegressor(SpectarBaseModel):
    """Piecewise linear RUL estimator with early degradation capping."""

    def __init__(
        self,
        model_id: str = "SPECTAR_RUL_GBM_REGRESSOR_V1.0",
        feature_names: Optional[List[str]] = None,
        max_iter: int = 100,
        learning_rate: float = 0.08,
        rul_cap: float = 125.0,
        random_seed: int = 42,
        dataset_id: str = "nasa_cmapss",
        domain: DomainType = DomainType.TURBOFAN_PROXY,
    ):
        meta = ModelMetadata(
            model_id=model_id,
            model_name="Piecewise Linear RUL Gradient Boosted Regressor",
            task=TaskType.RUL_PROGNOSTICS,
            version="1.0.0",
            algorithm="HistGradientBoostingRegressor",
            dataset_id=dataset_id,
            domain=domain,
            feature_names=feature_names or [],
            hyperparameters={
                "max_iter": max_iter,
                "learning_rate": learning_rate,
                "rul_cap": rul_cap,
                "random_seed": random_seed,
            },
            metrics={},
            status=ModelStatus.VALIDATED,
            known_limitations="Trained on turbofan benchmark data (NASA C-MAPSS); valid strictly as algorithmic proxy; unvalidated on aero-piston engines.",
        )
        super().__init__(meta)
        self.max_iter = max_iter
        self.learning_rate = learning_rate
        self.rul_cap = rul_cap
        self.random_seed = random_seed
        self.scaler_ = StandardScaler()
        self.estimator_ = HistGradientBoostingRegressor(
            max_iter=self.max_iter,
            learning_rate=self.learning_rate,
            random_state=self.random_seed,
            early_stopping=True,
            n_iter_no_change=8,
        )

    def fit(
        self,
        X: pd.DataFrame,
        y: Union[pd.Series, np.ndarray],
        groups: Optional[pd.Series] = None,
    ) -> "SpectarPiecewiseLinearRULRegressor":
        feats = self.metadata.feature_names if self.metadata.feature_names else X.select_dtypes(include=[np.number]).columns.tolist()
        self.metadata.feature_names = feats

        X_num = X[feats].select_dtypes(include=[np.number]).fillna(0.0)
        y_capped = np.clip(np.array(y), 0.0, self.rul_cap)

        X_scaled = self.scaler_.fit_transform(X_num)
        self.estimator_.fit(X_scaled, y_capped)
        self.is_fitted = True
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_num = X[self.metadata.feature_names].select_dtypes(include=[np.number]).fillna(0.0)
        X_scaled = self.scaler_.transform(X_num)
        raw_preds = self.estimator_.predict(X_scaled)
        return np.clip(raw_preds, 0.0, self.rul_cap)
