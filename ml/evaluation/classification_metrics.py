"""
PROJECT SPECTAR - Multi-Class Classification Evaluation Metrics
Computes Macro F1, Balanced Accuracy, Per-Class Precision/Recall, and Confusion Matrices.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)


class ClassificationEvaluator:
    """Evaluates multi-class fault classification performance with imbalance awareness."""

    @classmethod
    def evaluate(
        cls,
        y_true: Union[pd.Series, np.ndarray],
        y_pred: Union[pd.Series, np.ndarray],
        classes: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Calculates comprehensive suite of classification metrics."""
        y_t = np.array(y_true)
        y_p = np.array(y_pred)

        acc = float(accuracy_score(y_t, y_p))
        bal_acc = float(balanced_accuracy_score(y_t, y_p))
        macro_f1 = float(f1_score(y_t, y_p, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_t, y_p, average="weighted", zero_division=0))
        macro_precision = float(precision_score(y_t, y_p, average="macro", zero_division=0))
        macro_recall = float(recall_score(y_t, y_p, average="macro", zero_division=0))

        # Distinct labels present in ground truth or predictions
        unique_labels = sorted(list(set(y_t).union(set(y_p))))
        if not unique_labels:
            unique_labels = ["NOMINAL"]
        cm = confusion_matrix(y_t, y_p, labels=unique_labels)

        # Per-class metrics
        per_class_p = precision_score(y_t, y_p, labels=unique_labels, average=None, zero_division=0)
        per_class_r = recall_score(y_t, y_p, labels=unique_labels, average=None, zero_division=0)
        per_class_f = f1_score(y_t, y_p, labels=unique_labels, average=None, zero_division=0)

        per_class_summary = {}
        for idx, lbl in enumerate(unique_labels):
            per_class_summary[str(lbl)] = {
                "precision": round(float(per_class_p[idx]), 4),
                "recall": round(float(per_class_r[idx]), 4),
                "f1_score": round(float(per_class_f[idx]), 4),
                "support": int(np.sum(y_t == lbl)),
            }

        return {
            "accuracy": round(acc, 4),
            "balanced_accuracy": round(bal_acc, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "macro_precision": round(macro_precision, 4),
            "macro_recall": round(macro_recall, 4),
            "confusion_matrix": cm.tolist(),
            "classes": [str(c) for c in unique_labels],
            "per_class_metrics": per_class_summary,
        }
