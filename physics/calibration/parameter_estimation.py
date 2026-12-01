"""
PROJECT SPECTAR - Physical Parameter Estimator
Calibrates empirical coefficients against recorded ground run-up and flight data.
"""

from typing import Dict, List, Tuple, Any, Optional
import numpy as np


class ParameterEstimator:
    """Estimates uncalibrated physical constants via bounded optimization."""

    @staticmethod
    def estimate_friction_scale(
        observed_fric_torques: np.ndarray,
        model_fric_torques: np.ndarray,
    ) -> Tuple[float, float]:
        """
        Calculates optimal friction multiplier k_fric minimizing sum of squared errors:
        J(k) = sum( (T_obs - k * T_model)^2 )
        Returns: (optimal_scale, rmse)
        """
        if len(observed_fric_torques) == 0 or len(model_fric_torques) == 0:
            return (1.0, 0.0)

        y = np.array(observed_fric_torques)
        x = np.array(model_fric_torques)

        denominator = float(np.sum(x ** 2))
        if denominator <= 1e-6:
            return (1.0, 0.0)

        k_opt = float(np.sum(x * y) / denominator)
        # Constrain to physically reasonable bounds
        k_opt = float(np.clip(k_opt, 0.70, 1.40))

        residuals = y - (k_opt * x)
        rmse = float(np.sqrt(np.mean(residuals ** 2)))
        return (k_opt, rmse)

    @staticmethod
    def evaluate_model_fit(y_observed: np.ndarray, y_predicted: np.ndarray) -> Dict[str, float]:
        """Calculates standard regression fit metrics (RMSE, MAE, R2)."""
        y_obs = np.array(y_observed)
        y_pred = np.array(y_predicted)

        err = y_obs - y_pred
        mae = float(np.mean(np.abs(err)))
        rmse = float(np.sqrt(np.mean(err ** 2)))

        ss_tot = float(np.sum((y_obs - np.mean(y_obs)) ** 2))
        ss_res = float(np.sum(err ** 2))
        r2 = 1.0 - (ss_res / max(1e-6, ss_tot))

        return {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "r2_score": round(max(-1.0, r2), 4),
        }
