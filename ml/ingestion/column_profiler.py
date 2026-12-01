"""
Project SPECTAR - Column Profiler.
Computes statistical distributions, numerical ranges, unique cardinalities,
constant value anomalies, and physical plausibility checks across engine channels.
"""

from typing import Dict, Any, Optional
import numpy as np
import pandas as pd


class ColumnProfiler:
    """Profiles individual tabular series and computes physical and statistical properties."""

    @staticmethod
    def profile_series(series: pd.Series, column_name: str, max_samples: Optional[int] = 100_000) -> Dict[str, Any]:
        """Profiles a single column series."""
        total_count = len(series)
        null_count = int(series.isna().sum())
        null_pct = round((null_count / total_count * 100.0), 2) if total_count > 0 else 0.0

        valid_series = series.dropna()
        if max_samples and len(valid_series) > max_samples:
            valid_series = valid_series.sample(n=max_samples, random_state=42)

        nunique = int(valid_series.nunique())
        dtype_str = str(series.dtype)

        is_numeric = pd.api.types.is_numeric_dtype(series)

        profile = {
            "column_name": column_name,
            "data_type": dtype_str,
            "is_numeric": is_numeric,
            "total_count": total_count,
            "null_count": null_count,
            "null_pct": null_pct,
            "unique_count": nunique,
            "is_constant": nunique <= 1 and total_count > 0,
            "is_near_constant": False,
        }

        if is_numeric and len(valid_series) > 0:
            # Check for inf values
            inf_count = int(np.isinf(valid_series).sum())
            min_val = float(valid_series.min())
            max_val = float(valid_series.max())
            mean_val = float(valid_series.mean())
            std_val = float(valid_series.std()) if len(valid_series) > 1 else 0.0
            median_val = float(valid_series.median())
            q25 = float(valid_series.quantile(0.25))
            q75 = float(valid_series.quantile(0.75))

            is_near_constant = (std_val < 1e-6 and min_val == max_val)

            profile.update({
                "min": round(min_val, 4),
                "max": round(max_val, 4),
                "mean": round(mean_val, 4),
                "std": round(std_val, 4),
                "median": round(median_val, 4),
                "q25": round(q25, 4),
                "q75": round(q75, 4),
                "inf_count": inf_count,
                "is_near_constant": is_near_constant,
            })
        else:
            profile.update({
                "min": None,
                "max": None,
                "mean": None,
                "std": None,
                "median": None,
                "q25": None,
                "q75": None,
                "inf_count": 0,
                "top_categories": valid_series.value_counts().head(5).to_dict() if nunique > 0 else {},
            })

        return profile

    @classmethod
    def profile_dataframe(cls, df: pd.DataFrame, max_samples: Optional[int] = 100_000) -> Dict[str, Dict[str, Any]]:
        """Profiles all columns in a dataframe."""
        results = {}
        for col in df.columns:
            results[str(col)] = cls.profile_series(df[col], str(col), max_samples=max_samples)
        return results
