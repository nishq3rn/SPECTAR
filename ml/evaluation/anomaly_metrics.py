"""
PROJECT SPECTAR - Anomaly Detection Evaluation Metrics
Calculates Precision, Recall, F1, FPR, FNR, ROC-AUC, and PR-AUC.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    precision_recall_curve,
    auc,
    confusion_matrix,
)


class AnomalyEvaluator:
    """Evaluates unsupervised and semi-supervised anomaly detection models."""

    @classmethod
    def evaluate(
        cls,
        y_true: Union[pd.Series, np.ndarray],
        y_pred: Union[pd.Series, np.ndarray],
        scores: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Calculates anomaly detection performance metrics."""
        y_t = np.array(y_true, dtype=int)
        y_p = np.array(y_pred, dtype=int)

        precision = float(precision_score(y_t, y_p, zero_division=0))
        recall = float(recall_score(y_t, y_p, zero_division=0))
        f1 = float(f1_score(y_t, y_p, zero_division=0))

        cm = confusion_matrix(y_t, y_p, labels=[0, 1])
        tn, fp, fn, tp = cm.ravel()

        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0

        roc_auc = 0.5
        pr_auc = 0.0
        if scores is not None and len(np.unique(y_t)) > 1:
            try:
                roc_auc = float(roc_auc_score(y_t, scores))
                p_curve, r_curve, _ = precision_recall_curve(y_t, scores)
                pr_auc = float(auc(r_curve, p_curve))
            except Exception:
                pass

        return {
            "f1_score": round(f1, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "false_positive_rate": round(fpr, 4),
            "false_negative_rate": round(fnr, 4),
            "roc_auc": round(roc_auc, 4),
            "pr_auc": round(pr_auc, 4),
            "confusion_matrix": {
                "true_negatives": int(tn),
                "false_positives": int(fp),
                "false_negatives": int(fn),
                "true_positives": int(tp),
            },
        }
