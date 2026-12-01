"""
PROJECT SPECTAR - Feature Selection Strategy & Redundancy Investigation
Implements variance screening, collinearity reduction, and domain relevance scoring.
"""

import os
from typing import List, Dict, Tuple, Optional
import numpy as np
import pandas as pd


class FeatureSelector:
    """Performs multi-stage feature screening to eliminate noise, constants, and high redundancy."""

    @staticmethod
    def screen_variance(df: pd.DataFrame, variance_threshold: float = 1e-5) -> Tuple[List[str], List[str]]:
        """
        Screens columns based on variance.
        Returns: (retained_columns, rejected_columns)
        """
        retained = []
        rejected = []
        for col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) < 2:
                rejected.append(col)
                continue
            var = float(s.var())
            if var >= variance_threshold:
                retained.append(col)
            else:
                rejected.append(col)

        return retained, rejected

    @staticmethod
    def screen_collinearity(
        df: pd.DataFrame,
        candidate_columns: List[str],
        correlation_threshold: float = 0.98,
        priority_prefixes: Optional[List[str]] = None,
    ) -> Tuple[List[str], List[Tuple[str, str, float]]]:
        """
        Identifies and removes one of two highly correlated features (|r| > threshold).
        Prioritizes retention of higher engineering interpretability channels.
        """
        numeric_df = df[candidate_columns].select_dtypes(include=[np.number]).dropna(axis=0, how="any")
        if len(numeric_df) < 5 or len(candidate_columns) < 2:
            return candidate_columns, []

        corr = numeric_df.corr().abs()
        to_drop = set()
        pruned_pairs = []

        cols = corr.columns.tolist()
        for i in range(len(cols)):
            col_i = cols[i]
            if col_i in to_drop:
                continue
            for j in range(i + 1, len(cols)):
                col_j = cols[j]
                if col_j in to_drop:
                    continue

                r_val = float(corr.loc[col_i, col_j])
                if r_val >= correlation_threshold:
                    # Drop the one with lower priority or longer suffix
                    drop_col = col_j if len(col_j) >= len(col_i) else col_i
                    to_drop.add(drop_col)
                    pruned_pairs.append((col_i, col_j, round(r_val, 4)))

        retained = [c for c in candidate_columns if c not in to_drop]
        return retained, pruned_pairs

    @classmethod
    def generate_candidate_report(
        cls,
        df: pd.DataFrame,
        dataset_id: str,
        output_csv_path: Optional[str] = "data/manifests/feature_selection_candidates.csv",
    ) -> pd.DataFrame:
        """Evaluates all candidate features and archives their selection tier in a manifest."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        retained_var, rejected_var = cls.screen_variance(df[numeric_cols])
        final_selected, pruned_collinear = cls.screen_collinearity(df, retained_var)

        collinear_dict = {p[1]: (p[0], p[2]) for p in pruned_collinear}

        records = []
        for col in df.columns:
            if col in rejected_var:
                tier = "REJECTED_LOW_VARIANCE"
                reason = "Sample variance below 1e-5 threshold"
                corr_target, corr_val = "", 0.0
            elif col in collinear_dict:
                tier = "PRUNED_COLLINEAR"
                target, val = collinear_dict[col]
                reason = f"Redundant with {target} (r={val})"
                corr_target, corr_val = target, val
            elif col in final_selected:
                tier = "SELECTED_CANDIDATE"
                reason = "Passed variance and non-redundancy screening"
                corr_target, corr_val = "", 0.0
            else:
                tier = "METADATA_PASS_THROUGH"
                reason = "Non-numeric identifier or label column"
                corr_target, corr_val = "", 0.0

            records.append({
                "dataset_id": dataset_id,
                "feature_name": col,
                "selection_tier": tier,
                "screening_reason": reason,
                "redundant_with": corr_target,
                "redundancy_correlation": corr_val,
                "is_recommended_for_training": int(tier == "SELECTED_CANDIDATE"),
            })

        df_out = pd.DataFrame(records)
        if output_csv_path:
            os.makedirs(os.path.dirname(output_csv_path), exist_ok=True)
            df_out.to_csv(output_csv_path, index=False)

        return df_out
