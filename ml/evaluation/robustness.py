"""
PROJECT SPECTAR - Model Robustness & Perturbation Stress Testing
Evaluates model stability under Gaussian noise injection and simulated channel dropouts.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score


class RobustnessTester:
    """Applies controlled physical perturbations to evaluate model degradation bounds."""

    @classmethod
    def evaluate_noise_robustness(
        cls,
        model: Any,
        X_test: pd.DataFrame,
        y_test: Any,
        noise_levels: List[float] = [0.01, 0.03, 0.05],
        random_seed: int = 42,
    ) -> Dict[str, Any]:
        """Injects Gaussian noise proportional to channel variance and measures Macro F1 retention."""
        np.random.seed(random_seed)
        feats = model.metadata.feature_names
        X_num = X_test[feats].select_dtypes(include=[np.number]).copy()
        channel_stds = X_num.std().values

        # Baseline clean score
        clean_preds = model.predict(X_num)
        clean_f1 = float(f1_score(y_test, clean_preds, average="macro", zero_division=0))

        results = {
            "clean_macro_f1": round(clean_f1, 4),
            "perturbation_evaluations": [],
        }

        for eta in noise_levels:
            noise = np.random.normal(0.0, eta * channel_stds, size=X_num.shape)
            X_noisy = pd.DataFrame(X_num.values + noise, columns=feats, index=X_num.index)

            noisy_preds = model.predict(X_noisy)
            noisy_f1 = float(f1_score(y_test, noisy_preds, average="macro", zero_division=0))
            retention = (noisy_f1 / max(1e-6, clean_f1)) * 100.0

            results["perturbation_evaluations"].append({
                "noise_level_pct": round(eta * 100.0, 1),
                "perturbed_macro_f1": round(noisy_f1, 4),
                "f1_retention_pct": round(retention, 2),
            })

        return results

    @classmethod
    def evaluate_channel_dropout(
        cls,
        model: Any,
        X_test: pd.DataFrame,
        y_test: Any,
        n_drop_channels: int = 2,
        random_seed: int = 42,
    ) -> Dict[str, Any]:
        """Zeroes or mean-imputes randomly selected channels to evaluate missingness resilience."""
        np.random.seed(random_seed)
        feats = model.metadata.feature_names
        X_num = X_test[feats].select_dtypes(include=[np.number]).copy()

        # Clean score
        clean_preds = model.predict(X_num)
        clean_f1 = float(f1_score(y_test, clean_preds, average="macro", zero_division=0))

        # Randomly choose channels to drop
        drop_cols = np.random.choice(feats, size=min(n_drop_channels, len(feats)), replace=False)
        X_dropped = X_num.copy()
        for col in drop_cols:
            X_dropped[col] = X_dropped[col].mean()

        dropped_preds = model.predict(X_dropped)
        dropped_f1 = float(f1_score(y_test, dropped_preds, average="macro", zero_division=0))
        retention = (dropped_f1 / max(1e-6, clean_f1)) * 100.0

        return {
            "clean_macro_f1": round(clean_f1, 4),
            "dropped_channels": list(drop_cols),
            "dropped_macro_f1": round(dropped_f1, 4),
            "retention_pct": round(retention, 2),
        }
