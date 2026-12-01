"""
PROJECT SPECTAR - Flight Regime Error Analysis
Disaggregates model performance across operating conditions (IDLE, TAKEOFF, CLIMB, CRUISE, LOITER, DESCENT).
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, accuracy_score


class ErrorAnalyzer:
    """Dissects classification and anomaly errors across flight phases and operational regimes."""

    @classmethod
    def analyze_by_regime(
        cls,
        y_true: Union[pd.Series, np.ndarray],
        y_pred: Union[pd.Series, np.ndarray],
        regimes: Union[pd.Series, np.ndarray],
    ) -> Dict[str, Any]:
        """Calculates accuracy and error rates segmented by flight regime."""
        df_eval = pd.DataFrame({
            "y_true": np.array(y_true),
            "y_pred": np.array(y_pred),
            "regime": np.array(regimes),
        })

        regime_breakdown = {}
        for reg, group in df_eval.groupby("regime"):
            acc = float(accuracy_score(group["y_true"], group["y_pred"]))
            f1 = float(f1_score(group["y_true"], group["y_pred"], average="macro", zero_division=0))
            n_errors = int(np.sum(group["y_true"] != group["y_pred"]))

            regime_breakdown[str(reg)] = {
                "sample_count": len(group),
                "error_count": n_errors,
                "error_rate": round(n_errors / len(group), 4),
                "accuracy": round(acc, 4),
                "macro_f1": round(f1, 4),
            }

        return {
            "overall_samples": len(df_eval),
            "overall_errors": int(np.sum(df_eval["y_true"] != df_eval["y_pred"])),
            "regimes_analyzed": list(regime_breakdown.keys()),
            "regime_breakdown": regime_breakdown,
        }
