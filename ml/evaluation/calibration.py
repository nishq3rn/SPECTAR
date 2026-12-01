"""
PROJECT SPECTAR - Probability Calibration & Reliability Assessment
Computes Brier score, Expected Calibration Error (ECE), and reliability diagram points.
"""

from typing import Dict, List, Optional, Any, Union
import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss


class CalibrationEvaluator:
    """Evaluates whether model confidence reflects true operational empirical probabilities."""

    @classmethod
    def evaluate_binary_calibration(
        cls,
        y_true: Union[pd.Series, np.ndarray],
        y_prob: Union[pd.Series, np.ndarray],
        n_bins: int = 10,
    ) -> Dict[str, Any]:
        """Calculates Brier score and Expected Calibration Error (ECE)."""
        y_t = np.array(y_true, dtype=int)
        y_p = np.array(y_prob, dtype=float)

        brier = float(brier_score_loss(y_t, y_p))

        # Binning for ECE
        bins = np.linspace(0.0, 1.0, n_bins + 1)
        bin_indices = np.digitize(y_p, bins) - 1

        ece = 0.0
        n_samples = len(y_t)
        diagram = []

        for b in range(n_bins):
            mask = (bin_indices == b)
            bin_size = int(np.sum(mask))
            if bin_size > 0:
                bin_acc = float(np.mean(y_t[mask]))
                bin_conf = float(np.mean(y_p[mask]))
                ece += (bin_size / n_samples) * abs(bin_acc - bin_conf)
                diagram.append({
                    "bin_index": b,
                    "bin_range": f"[{bins[b]:.2f}, {bins[b+1]:.2f}]",
                    "sample_count": bin_size,
                    "mean_confidence": round(bin_conf, 4),
                    "empirical_accuracy": round(bin_acc, 4),
                })

        return {
            "brier_score": round(brier, 4),
            "expected_calibration_error": round(ece, 4),
            "is_well_calibrated": bool(ece < 0.08),
            "reliability_diagram": diagram,
        }
