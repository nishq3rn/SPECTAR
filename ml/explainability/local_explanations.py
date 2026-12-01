"""
PROJECT SPECTAR - Local Sample-Level Explainability
Evaluates per-prediction feature attribution, baseline deviation, and decision drivers.
"""

from typing import Dict, List, Optional, Any
import numpy as np
import pandas as pd


class LocalExplainer:
    """Computes sample-level feature contributions relative to nominal baselines."""

    @classmethod
    def explain_sample(
        cls,
        model: Any,
        sample_df: pd.DataFrame,
        baseline_means: Optional[pd.Series] = None,
        baseline_stds: Optional[pd.Series] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """Calculates top feature contributions for a single inference row."""
        if hasattr(model, "explain"):
            try:
                return model.explain(sample_df, sample_idx=0)
            except Exception:
                pass

        feats = model.metadata.feature_names
        row = sample_df[feats].iloc[0]

        # Use normalized deviation if baseline provided
        if baseline_means is not None and baseline_stds is not None:
            devs = ((row - baseline_means) / baseline_stds.clip(lower=1e-6)).abs()
            top_feats = devs.sort_values(ascending=False).head(top_k)
            contributions = [
                {
                    "feature": f,
                    "observed": float(row[f]),
                    "nominal": float(baseline_means.get(f, 0.0)),
                    "z_score": round(float(top_feats[f]), 2),
                }
                for f in top_feats.index
            ]
        else:
            top_feats = row.abs().sort_values(ascending=False).head(top_k)
            contributions = [
                {"feature": f, "observed": float(row[f])}
                for f in top_feats.index
            ]

        preds = model.predict(sample_df)
        pred_val = preds[0]

        return {
            "prediction": str(pred_val),
            "feature_contributions": contributions,
            "summary": f"Prediction: {pred_val}. Top contributing channel: {contributions[0]['feature']}.",
        }
