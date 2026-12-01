"""
PROJECT SPECTAR - Local Parameter Sensitivity Analyzer
Evaluates output sensitivity to physical parameters via centered finite differences.
"""

from typing import Callable, Dict, Any, List
import numpy as np


class SensitivityAnalyzer:
    """Computes normalized parameter sensitivities dY/dTheta * (Theta/Y)."""

    @staticmethod
    def compute_local_sensitivity(
        eval_func: Callable[[Dict[str, float]], float],
        nominal_params: Dict[str, float],
        target_param: str,
        perturbation_pct: float = 2.0,
    ) -> Dict[str, float]:
        """
        Computes centered finite difference sensitivity:
        S = (Y(theta + h) - Y(theta - h)) / (2 * h) * (theta_0 / Y_0)
        """
        theta_0 = nominal_params[target_param]
        y_0 = eval_func(nominal_params)

        h = (perturbation_pct / 100.0) * theta_0
        if abs(h) <= 1e-9:
            return {"sensitivity_derivative": 0.0, "normalized_sensitivity": 0.0}

        params_plus = dict(nominal_params)
        params_plus[target_param] = theta_0 + h
        y_plus = eval_func(params_plus)

        params_minus = dict(nominal_params)
        params_minus[target_param] = theta_0 - h
        y_minus = eval_func(params_minus)

        dydtheta = (y_plus - y_minus) / (2.0 * h)
        s_norm = dydtheta * (theta_0 / max(1e-6, abs(y_0)))

        return {
            "parameter": target_param,
            "nominal_value": theta_0,
            "nominal_output": y_0,
            "sensitivity_derivative": round(float(dydtheta), 6),
            "normalized_elasticity": round(float(s_norm), 4),
        }
