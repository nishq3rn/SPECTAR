"""
PROJECT SPECTAR - Feature Quality & Statistical Validation
Evaluates feature completeness, variability, distribution characteristics,
collinearity, and temporal stability.
"""

import os
from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd


class FeatureValidator:
    """Assesses statistical quality, completeness, and redundancy of engineered features."""

    @staticmethod
    def audit_completeness(df: pd.DataFrame) -> pd.DataFrame:
        """Audits missingness and valid sample counts across all columns."""
        n_rows = len(df)
        records = []
        for col in df.columns:
            n_missing = int(df[col].isna().sum())
            pct_missing = (n_missing / n_rows * 100.0) if n_rows > 0 else 0.0
            records.append({
                "column_name": col,
                "total_records": n_rows,
                "valid_records": n_rows - n_missing,
                "missing_count": n_missing,
                "missing_percentage": round(pct_missing, 3),
            })
        return pd.DataFrame(records)

    @staticmethod
    def audit_variability(df: pd.DataFrame, std_threshold: float = 1e-6) -> pd.DataFrame:
        """Identifies constant and near-constant columns with variance below threshold."""
        records = []
        for col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) == 0:
                is_const = True
                std_val = 0.0
                mean_val = 0.0
                n_unique = 0
            else:
                std_val = float(s.std())
                mean_val = float(s.mean())
                n_unique = int(s.nunique())
                is_const = (std_val < std_threshold) or (n_unique <= 1)

            records.append({
                "column_name": col,
                "mean": round(mean_val, 4),
                "std": round(std_val, 6),
                "unique_values": n_unique,
                "is_near_constant": int(is_const),
            })
        return pd.DataFrame(records)

    @staticmethod
    def audit_distributions(df: pd.DataFrame) -> pd.DataFrame:
        """Computes skewness, kurtosis, and boundary statistics for numerical channels."""
        records = []
        for col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s) > 4:
                skew_val = float(s.skew())
                kurt_val = float(s.kurt())
                min_val = float(s.min())
                max_val = float(s.max())
                q25 = float(s.quantile(0.25))
                q75 = float(s.quantile(0.75))
            else:
                skew_val, kurt_val, min_val, max_val, q25, q75 = 0.0, 0.0, 0.0, 0.0, 0.0, 0.0

            records.append({
                "column_name": col,
                "min": round(min_val, 4),
                "q25": round(q25, 4),
                "q75": round(q75, 4),
                "max": round(max_val, 4),
                "skewness": round(skew_val, 3),
                "kurtosis": round(kurt_val, 3),
            })
        return pd.DataFrame(records)

    @staticmethod
    def audit_collinearity(
        df: pd.DataFrame,
        correlation_threshold: float = 0.98,
    ) -> List[Tuple[str, str, float]]:
        """Identifies highly collinear / redundant feature pairs (|r| > threshold)."""
        numeric_df = df.select_dtypes(include=[np.number]).dropna(axis=1, how="all")
        # Drop constant columns before correlation
        stds = numeric_df.std()
        valid_cols = stds[stds > 1e-6].index.tolist()
        if len(valid_cols) < 2:
            return []

        corr_matrix = numeric_df[valid_cols].corr().abs()
        redundant_pairs = []

        cols = corr_matrix.columns
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                r_val = float(corr_matrix.iloc[i, j])
                if r_val >= correlation_threshold:
                    redundant_pairs.append((cols[i], cols[j], round(r_val, 4)))

        return redundant_pairs

    @classmethod
    def generate_quality_report(
        cls,
        df: pd.DataFrame,
        dataset_id: str = "dataset",
        output_csv_path: Optional[str] = None,
    ) -> pd.DataFrame:
        """Compiles unified quality and statistical validation report for all features."""
        comp = cls.audit_completeness(df).set_index("column_name")
        var = cls.audit_variability(df).set_index("column_name")
        dist = cls.audit_distributions(df).set_index("column_name")

        report = comp.join(var).join(dist).reset_index()
        report.insert(0, "dataset_id", dataset_id)

        # Quality evaluation tag:
        status_col = []
        for _, row in report.iterrows():
            if row["missing_percentage"] > 20.0:
                status_col.append("REJECTED_HIGH_MISSINGNESS")
            elif row["is_near_constant"] == 1:
                status_col.append("WARNING_LOW_VARIANCE")
            else:
                status_col.append("VALIDATED")

        report["quality_status"] = status_col

        if output_csv_path:
            os.makedirs(os.path.dirname(output_csv_path), exist_ok=True)
            report.to_csv(output_csv_path, index=False)

        return report
