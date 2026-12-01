"""
PROJECT SPECTAR - Global Model Explainability
Extracts tree-based feature importances and permutation feature rankings across groups.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance


class GlobalExplainer:
    """Computes dataset-wide feature importance and stability rankings."""

    @classmethod
    def get_tree_feature_importances(cls, model: Any, top_k: int = 10) -> List[Dict[str, Any]]:
        """Extracts native Gini/MDI feature importances from tree-based estimators."""
        if hasattr(model, "feature_importances_") and model.feature_importances_ is not None:
            s = model.feature_importances_.head(top_k)
            return [{"feature": feat, "importance": round(float(val), 4)} for feat, val in s.items()]
        elif hasattr(model, "estimator_") and hasattr(model.estimator_, "feature_importances_"):
            feats = model.metadata.feature_names
            raw_imp = model.estimator_.feature_importances_
            s = pd.Series(raw_imp, index=feats).sort_values(ascending=False).head(top_k)
            return [{"feature": feat, "importance": round(float(val), 4)} for feat, val in s.items()]
        return []

    @classmethod
    def compute_permutation_importance(
        cls,
        model: Any,
        X_val: pd.DataFrame,
        y_val: Any,
        top_k: int = 10,
        n_repeats: int = 5,
        random_seed: int = 42,
    ) -> List[Dict[str, Any]]:
        """Calculates model-agnostic permutation feature importances on validation data."""
        feats = model.metadata.feature_names
        X_num = X_val[feats].select_dtypes(include=[np.number]).fillna(0.0)

        res = permutation_importance(
            model.estimator_ if hasattr(model, "estimator_") else model,
            X_num,
            y_val,
            n_repeats=n_repeats,
            random_state=random_seed,
            n_jobs=-1,
        )

        s = pd.Series(res.importances_mean, index=feats).sort_values(ascending=False).head(top_k)
        return [
            {
                "feature": feat,
                "importance_mean": round(float(s[feat]), 4),
                "importance_std": round(float(res.importances_std[feats.index(feat)]), 4),
            }
            for feat in s.index
        ]
