"""
PROJECT SPECTAR - Anomaly Threshold Calibration
Calibrates anomaly thresholds on validation sets without test data leakage.
"""

from typing import Dict, Optional, Tuple
import numpy as np


class ThresholdCalibrator:
    """Computes decision threshold from validation fold metrics."""

    @staticmethod
    def calibrate_by_nominal_quantile(
        validation_nominal_scores: np.ndarray,
        target_false_alarm_rate: float = 0.02,
    ) -> float:
        """
        Calculates threshold corresponding to 1.0 - target_false_alarm_rate
        evaluated exclusively on clean nominal validation samples.
        """
        q = (1.0 - target_false_alarm_rate) * 100.0
        return float(np.percentile(validation_nominal_scores, q))

    @staticmethod
    def calibrate_by_f1_score(
        validation_scores: np.ndarray,
        validation_labels: np.ndarray,
        n_candidates: int = 50,
    ) -> Tuple[float, float]:
        """
        Searches candidate thresholds on validation fold to maximize F1 score.
        Returns (best_threshold, best_f1).
        """
        min_s = float(np.min(validation_scores))
        max_s = float(np.max(validation_scores))
        candidates = np.linspace(min_s, max_s, n_candidates)

        best_f1 = -1.0
        best_tau = float(np.median(validation_scores))

        for tau in candidates:
            preds = (validation_scores > tau).astype(int)
            tp = int(np.sum((preds == 1) & (validation_labels == 1)))
            fp = int(np.sum((preds == 1) & (validation_labels == 0)))
            fn = int(np.sum((preds == 0) & (validation_labels == 1)))

            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (2.0 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0

            if f1 > best_f1:
                best_f1 = f1
                best_tau = tau

        return best_tau, best_f1
