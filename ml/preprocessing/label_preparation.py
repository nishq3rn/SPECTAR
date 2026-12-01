"""
PROJECT SPECTAR - Target Label Preparation Module
Phase 3: Intelligent Data Preprocessing and Signal Quality Analysis

Standardizes target labels for AI/ML tasks:
1. Binary anomaly detection: is_anomaly (0: Nominal, 1: Anomaly/Fault)
2. Multiclass fault classification: fault_category (standardized taxonomy)
3. Continuous fault severity / degradation degree: fault_severity (0.0 - 1.0)
4. Remaining Useful Life (RUL): rul_cycles or rul_units (piecewise linear capped)
Always preserves original raw label strings for 100% auditability.
"""

from typing import Dict, Any, Optional, List
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger("spectar.preprocessing.label_preparation")


class LabelPreparer:
    """Prepares and standardizes target labels across diverse engine and aviation datasets."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.label_mapping = self.config.get("label_mapping", {})
        self.rul_config = self.config.get("rul_config", {})

    def prepare_labels(
        self,
        df: pd.DataFrame,
        raw_label_col: Optional[str] = None,
        default_label: str = "NOMINAL",
        default_anomaly: int = 0,
    ) -> pd.DataFrame:
        """
        Standardizes labels:
        - raw_label: preserved original label
        - fault_category: standardized aerospace taxonomy
        - is_anomaly: binary (0 = nominal, 1 = faulty/anomalous)
        - fault_severity: normalized 0.0 - 1.0
        """
        df_out = df.copy()

        if raw_label_col and raw_label_col in df_out.columns:
            df_out["raw_label"] = df_out[raw_label_col].astype(str)
        else:
            df_out["raw_label"] = default_label

        # Map to standardized category
        if self.label_mapping:
            df_out["fault_category"] = df_out["raw_label"].map(
                lambda val: self.label_mapping.get(val, {}).get("category", default_label)
            )
            df_out["is_anomaly"] = df_out["raw_label"].map(
                lambda val: self.label_mapping.get(val, {}).get("is_anomaly", default_anomaly)
            )
            df_out["fault_severity"] = df_out["raw_label"].map(
                lambda val: self.label_mapping.get(val, {}).get("severity", 0.0)
            )
        else:
            # Fallback heuristic if no explicit map
            df_out["fault_category"] = df_out["raw_label"]
            df_out["is_anomaly"] = (df_out["raw_label"].str.upper() != "NOMINAL").astype(int)
            df_out["fault_severity"] = df_out["is_anomaly"].astype(float)

        return df_out

    def compute_piecewise_linear_rul(
        self,
        df: pd.DataFrame,
        group_col: str = "unit_number",
        time_col: str = "time_cycles",
        max_rul: float = 125.0,
        rul_col: str = "rul_cycles",
    ) -> pd.DataFrame:
        """
        Computes piecewise linear Remaining Useful Life (RUL) for run-to-failure trajectories.
        For each unit:
        rul = min(max_rul, max_cycle - current_cycle)
        """
        df_out = df.copy()
        if group_col not in df_out.columns or time_col not in df_out.columns:
            logger.warning("group_col or time_col missing for RUL computation.")
            df_out[rul_col] = np.nan
            return df_out

        max_cycles = df_out.groupby(group_col)[time_col].transform("max")
        raw_rul = max_cycles - df_out[time_col]
        df_out[rul_col] = np.minimum(raw_rul, max_rul)
        return df_out
