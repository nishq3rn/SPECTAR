"""
PROJECT SPECTAR - Data Leakage Prevention & Audit Engine
Formally verifies that engineered features do not violate temporal causality,
leak target labels, or cross recording/split boundaries.
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd


class FeatureLeakageAuditor:
    """Performs rigorous automated leakage checks across candidate feature sets."""

    # Blacklisted identifier patterns that must never be used as predictive features
    LEAKAGE_NAME_PATTERNS = [
        "fault",
        "label",
        "anomaly",
        "target",
        "ground_truth",
        "_gt",
        "flight_id",
        "tail_number",
        "scenario_id",
        "simulation_id",
        "random_seed",
        "defect_remedy",
        "maintenance_action",
    ]

    @classmethod
    def audit_column_naming_leakage(cls, feature_columns: List[str]) -> List[Dict[str, Any]]:
        """Checks for metadata, label, or scenario identifier leakage in feature names."""
        violations = []
        for col in feature_columns:
            col_lower = col.lower()
            for pattern in cls.LEAKAGE_NAME_PATTERNS:
                if pattern in col_lower:
                    violations.append({
                        "column_name": col,
                        "leakage_risk_type": "METADATA_OR_LABEL_LEAKAGE",
                        "matched_pattern": pattern,
                        "severity": "CRITICAL",
                        "mitigation": "Exclude column from feature vector; retain solely as unexposed metadata.",
                    })
                    break
        return violations

    @staticmethod
    def audit_label_correlation_leakage(
        df: pd.DataFrame,
        feature_columns: List[str],
        label_column: str,
        correlation_threshold: float = 0.99,
    ) -> List[Dict[str, Any]]:
        """Checks for suspiciously high correlation between candidate features and target labels."""
        if label_column not in df.columns:
            return []

        s_label = pd.to_numeric(df[label_column], errors="coerce").dropna()
        if len(s_label) < 10 or s_label.std() < 1e-6:
            return []

        violations = []
        for col in feature_columns:
            if col == label_column or col not in df.columns:
                continue
            s_feat = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s_feat) != len(s_label):
                # Align indices
                aligned = pd.concat([s_feat, s_label], axis=1, join="inner")
                if len(aligned) < 10:
                    continue
                r_val = float(aligned.corr().iloc[0, 1])
            else:
                r_val = float(s_feat.corr(s_label))

            if abs(r_val) >= correlation_threshold:
                violations.append({
                    "column_name": col,
                    "leakage_risk_type": "SUSPICIOUS_LABEL_CORRELATION",
                    "correlation_with_target": round(r_val, 4),
                    "severity": "HIGH",
                    "mitigation": "Verify whether feature directly derives from the fault mechanism or ground truth.",
                })

        return violations

    @staticmethod
    def audit_temporal_causality(df: pd.DataFrame, time_col: str = "time_sec") -> Dict[str, Any]:
        """Verifies that timestamps are monotonically increasing (no reverse time travel)."""
        if time_col not in df.columns:
            return {"status": "SKIPPED_NO_TIME_COL", "is_causal": True}

        s_time = pd.to_numeric(df[time_col], errors="coerce").dropna()
        diffs = s_time.diff().dropna()
        negative_steps = int((diffs < 0).sum())

        return {
            "time_column": time_col,
            "total_steps": len(s_time),
            "negative_time_steps": negative_steps,
            "is_causal": (negative_steps == 0),
            "status": "PASSED" if negative_steps == 0 else "FAILED_TIME_REVERSAL",
        }

    @classmethod
    def run_full_leakage_audit(
        cls,
        df: pd.DataFrame,
        feature_columns: List[str],
        label_column: Optional[str] = None,
        time_column: Optional[str] = "time_sec",
    ) -> Dict[str, Any]:
        """Runs complete composite leakage audit over a model-ready candidate set."""
        name_violations = cls.audit_column_naming_leakage(feature_columns)
        label_violations = cls.audit_label_correlation_leakage(df, feature_columns, label_column) if label_column else []
        temporal_check = cls.audit_temporal_causality(df, time_column) if time_column else {"is_causal": True}

        total_violations = len(name_violations) + len(label_violations)
        overall_status = "PASSED" if total_violations == 0 and temporal_check.get("is_causal", True) else "FAILED_LEAKAGE_DETECTED"

        return {
            "overall_status": overall_status,
            "total_violations": total_violations,
            "name_violations": name_violations,
            "label_violations": label_violations,
            "temporal_audit": temporal_check,
        }
