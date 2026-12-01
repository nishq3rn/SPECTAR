"""
Project SPECTAR - Outlier Investigation & Physical Plausibility Analysis.
Applies physical aero-engine constraints, robust statistical fences, and diagnostic
classification to detect anomalies without blindly dropping extreme physical states.
"""

from typing import Dict, Any, Tuple, List, Optional
import numpy as np
import pandas as pd


class OutlierAnalyzer:
    """Investigates extreme observations and flags physical vs transducer anomalies."""

    def __init__(self, bounds: Optional[Dict[str, Any]] = None):
        self.bounds = bounds or {}

    def flag_outliers(
        self,
        df: pd.DataFrame,
        target_columns: List[str],
    ) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Flags outliers based on bounds and returns flagged dataframe + summary report."""
        df_out = df.copy()
        report = {}

        for col in target_columns:
            if col not in df_out.columns:
                continue

            raw_series = df_out[col].dropna()
            if len(raw_series) == 0:
                continue

            col_bounds = self.bounds.get(col, None)
            if col_bounds is not None:
                if isinstance(col_bounds, list) and len(col_bounds) == 2:
                    lower, upper = col_bounds[0], col_bounds[1]
                elif isinstance(col_bounds, dict):
                    lower = col_bounds.get("min", -np.inf)
                    upper = col_bounds.get("max", np.inf)
                else:
                    lower, upper = -np.inf, np.inf
            else:
                q25 = float(raw_series.quantile(0.25))
                q75 = float(raw_series.quantile(0.75))
                iqr = q75 - q25
                lower, upper = q25 - 3.0 * iqr, q75 + 3.0 * iqr

            outlier_mask = (df_out[col] < lower) | (df_out[col] > upper)
            outlier_count = int(outlier_mask.sum())
            df_out[f"{col}_outlier_flag"] = outlier_mask.astype(int)

            report[col] = {
                "outlier_count": outlier_count,
                "outlier_pct": round(outlier_count / len(df_out) * 100.0, 3) if len(df_out) > 0 else 0.0,
                "min_val": round(float(raw_series.min()), 4),
                "max_val": round(float(raw_series.max()), 4),
                "lower_bound": lower,
                "upper_bound": upper,
            }

        return df_out, report

    @staticmethod
    def audit_column_plausibility(
        series: pd.Series,
        col_name: str,
        bounds: Dict[str, float],
        dataset_id: str,
    ) -> Tuple[pd.Series, List[Dict[str, Any]]]:
        """Audits series against physical bounds and returns boolean flag series and registry entries."""
        valid_series = series.dropna()
        if len(valid_series) == 0:
            return pd.Series(0, index=series.index), []

        min_bound = bounds.get("min", -np.inf)
        max_bound = bounds.get("max", np.inf)
        hard_max = bounds.get("hard_max", max_bound)

        # Statistical IQR fences
        q25 = float(valid_series.quantile(0.25))
        q75 = float(valid_series.quantile(0.75))
        iqr = q75 - q25
        lower_fence = q25 - 3.0 * iqr
        upper_fence = q75 + 3.0 * iqr

        # Evaluate physical violations
        physical_lower_mask = series < min_bound
        physical_upper_mask = series > max_bound
        hard_violation_mask = series > hard_max

        total_violations = int((physical_lower_mask | physical_upper_mask).sum())
        flag_series = (physical_lower_mask | physical_upper_mask).astype(int)

        registry_records = []
        if total_violations > 0:
            registry_records.append({
                "dataset_id": dataset_id,
                "column_name": col_name,
                "total_samples": len(series),
                "lower_physical_bound": min_bound,
                "upper_physical_bound": max_bound,
                "hard_safety_limit": hard_max,
                "iqr_lower_fence": round(lower_fence, 4),
                "iqr_upper_fence": round(upper_fence, 4),
                "observed_min": round(float(valid_series.min()), 4),
                "observed_max": round(float(valid_series.max()), 4),
                "violations_count": total_violations,
                "violation_pct": round(total_violations / len(series) * 100.0, 3),
                "classification": "SUSPECTED_PHYSICAL_FAULT" if not hard_violation_mask.any() else "INVALID_TRANSDUCER_OUTLIER",
                "action_taken": "FLAGGED_IN_METADATA_PRESERVED_IN_DATASET",
            })

        return flag_series, registry_records

    @classmethod
    def audit_dataframe(
        cls,
        df: pd.DataFrame,
        bounds_config: Dict[str, Dict[str, float]],
        dataset_id: str,
    ) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
        """Audits all configured columns in dataframe and adds flag columns."""
        df_out = df.copy()
        all_records = []

        for col, bounds in bounds_config.items():
            if col not in df_out.columns:
                continue

            flags, records = cls.audit_column_plausibility(df_out[col], col, bounds, dataset_id)
            if records:
                all_records.extend(records)
                df_out[f"{col}_outlier_flag"] = flags

        return df_out, all_records
