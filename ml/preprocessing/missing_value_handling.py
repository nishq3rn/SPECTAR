"""
Project SPECTAR - Missing-Value Handling.
Applies bounded causal interpolation for short telemetry gaps, creates explicit
missingness indicators, and prevents unphysical sensor channel fabrication.
"""

from typing import Dict, Any, Tuple, List, Optional
import pandas as pd
import numpy as np


class MissingValueHandler:
    """Manages missing values, bounded gap interpolation, and missingness indicators."""

    def __init__(self, policy: Optional[Dict[str, Any]] = None):
        self.policy = policy or {}

    def impute_forward_causal(
        self,
        df: pd.DataFrame,
        target_columns: List[str],
        add_indicator: bool = True,
        max_gap: int = 5,
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Applies causal forward-fill with optional missingness indicators."""
        df_out = df.copy()
        report = {}

        for col in target_columns:
            if col not in df_out.columns:
                continue

            raw_series = df_out[col]
            null_count_before = int(raw_series.isna().sum())
            null_pct_before = round((null_count_before / len(df_out) * 100.0), 2) if len(df_out) > 0 else 0.0

            if add_indicator and null_count_before > 0:
                df_out[f"{col}_isna"] = raw_series.isna().astype(int)

            interpolated = raw_series.ffill(limit=max_gap)
            imputed_count = int(raw_series.isna().sum() - interpolated.isna().sum())
            null_count_after = int(interpolated.isna().sum())
            df_out[col] = interpolated

            report[col] = {
                "missing_before_pct": null_pct_before,
                "null_count_before": null_count_before,
                "imputed_count": imputed_count,
                "unimputed_count": null_count_after,
                "null_pct_after": round((null_count_after / len(df_out) * 100.0), 2) if len(df_out) > 0 else 0.0,
            }

        return df_out, report

    @staticmethod
    def handle_missingness(
        df: pd.DataFrame,
        target_columns: List[str],
        policy: Dict[str, Any],
        dataset_id: str,
        sampling_rate_hz: float = 1.0,
    ) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
        """Handles missing values according to dataset-specific policy."""
        df_out = df.copy()
        max_gap_sec = policy.get("max_interpolation_gap_seconds", 0.0)
        max_gap_samples = int(max_gap_sec * sampling_rate_hz) if sampling_rate_hz > 0 else 0
        create_indicators = policy.get("create_indicator_columns", False)
        method = policy.get("interpolation_method", "linear")

        missingness_records = []

        for col in target_columns:
            if col not in df_out.columns:
                continue

            raw_series = df_out[col]
            null_count_before = int(raw_series.isna().sum())
            null_pct_before = round((null_count_before / len(df_out) * 100.0), 2) if len(df_out) > 0 else 0.0

            # Create indicator column if requested
            if create_indicators and null_count_before > 0:
                df_out[f"{col}_isna"] = raw_series.isna().astype(int)

            null_count_after = null_count_before
            imputed_count = 0

            # Apply bounded interpolation if gaps exist and policy permits
            if null_count_before > 0 and max_gap_samples > 0:
                if method == "linear":
                    interpolated = raw_series.interpolate(
                        method="linear",
                        limit=max_gap_samples,
                        limit_direction="forward",
                    )
                elif method == "forward_fill":
                    interpolated = raw_series.ffill(limit=max_gap_samples)
                else:
                    interpolated = raw_series

                imputed_count = int(raw_series.isna().sum() - interpolated.isna().sum())
                null_count_after = int(interpolated.isna().sum())
                df_out[col] = interpolated

            null_pct_after = round((null_count_after / len(df_out) * 100.0), 2) if len(df_out) > 0 else 0.0

            missingness_records.append({
                "dataset_id": dataset_id,
                "column_name": col,
                "null_count_before": null_count_before,
                "null_pct_before": null_pct_before,
                "imputed_count": imputed_count,
                "null_count_after": null_count_after,
                "null_pct_after": null_pct_after,
                "interpolation_method": method if imputed_count > 0 else "none",
                "max_gap_samples_allowed": max_gap_samples,
            })

        return df_out, missingness_records
