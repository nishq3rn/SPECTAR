"""
Project SPECTAR - Missingness & Data Quality Analyzer.
Audits missing, null, NaN, and unpopulated columns across candidate datasets.
"""

from typing import Dict, Any, List
import pandas as pd


class MissingnessAnalyzer:
    """Analyzes missingness, unpopulated sensors, and channel completeness."""

    @staticmethod
    def audit_missingness(df: pd.DataFrame) -> Dict[str, Any]:
        """Calculates column-by-column missingness and dataset-level completeness metrics."""
        total_rows = len(df)
        if total_rows == 0:
            return {
                "total_rows": 0,
                "overall_missing_pct": 0.0,
                "fully_populated_columns": 0,
                "unpopulated_columns": 0,
                "column_missingness": {},
            }

        col_missing = {}
        total_missing_cells = 0
        total_cells = total_rows * len(df.columns)

        fully_populated = 0
        unpopulated = 0
        low_missing = 0  # < 1%
        moderate_missing = 0  # 1% - 10%
        severe_missing = 0  # > 10%

        for col in df.columns:
            null_count = int(df[col].isna().sum())
            null_pct = round((null_count / total_rows) * 100.0, 2)
            total_missing_cells += null_count

            if null_pct == 0.0:
                tier = "COMPLETE"
                fully_populated += 1
            elif null_pct < 1.0:
                tier = "LOW"
                low_missing += 1
            elif null_pct <= 10.0:
                tier = "MODERATE"
                moderate_missing += 1
            elif null_pct < 100.0:
                tier = "SEVERE"
                severe_missing += 1
            else:
                tier = "EMPTY"
                unpopulated += 1

            col_missing[str(col)] = {
                "null_count": null_count,
                "null_pct": null_pct,
                "completeness_tier": tier,
            }

        overall_missing_pct = round((total_missing_cells / total_cells) * 100.0, 2) if total_cells > 0 else 0.0

        return {
            "total_rows": total_rows,
            "total_columns": len(df.columns),
            "total_cells": total_cells,
            "total_missing_cells": total_missing_cells,
            "overall_missing_pct": overall_missing_pct,
            "fully_populated_count": fully_populated,
            "low_missing_count": low_missing,
            "moderate_missing_count": moderate_missing,
            "severe_missing_count": severe_missing,
            "unpopulated_count": unpopulated,
            "column_missingness": col_missing,
        }
