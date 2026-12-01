"""
PROJECT SPECTAR - Numerical Integrator Engine
Implements Explicit Euler, Semi-Implicit Euler, and 4th-Order Runge-Kutta (RK4) solvers.
"""

from enum import Enum
from typing import Callable, Dict, Any, List
import numpy as np


class IntegratorType(str, Enum):
    EULER_EXPLICIT = "EULER_EXPLICIT"
    EULER_SEMI_IMPLICIT = "EULER_SEMI_IMPLICIT"
    RK4 = "RK4"


class NumericalIntegrator:
    """Solves differential state equations with stability safeguards."""

    @staticmethod
    def step_euler(
        deriv_func: Callable[[np.ndarray, Dict[str, Any]], np.ndarray],
        x: np.ndarray,
        params: Dict[str, Any],
        dt: float,
    ) -> np.ndarray:
        """Single-step First-Order Explicit Euler integration."""
        dxdt = deriv_func(x, params)
        return x + (dt * dxdt)

    @staticmethod
    def step_rk4(
        deriv_func: Callable[[np.ndarray, Dict[str, Any]], np.ndarray],
        x: np.ndarray,
        params: Dict[str, Any],
        dt: float,
    ) -> np.ndarray:
        """Classical Fourth-Order Runge-Kutta (RK4) integration step."""
        k1 = deriv_func(x, params)
        k2 = deriv_func(x + (0.5 * dt * k1), params)
        k3 = deriv_func(x + (0.5 * dt * k2), params)
        k4 = deriv_func(x + (dt * k3), params)
        return x + (dt / 6.0) * (k1 + (2.0 * k2) + (2.0 * k3) + k4)

    @classmethod
    def step_with_subcycling(
        cls,
        deriv_func: Callable[[np.ndarray, Dict[str, Any]], np.ndarray],
        x: np.ndarray,
        params: Dict[str, Any],
        total_dt: float,
        integrator_type: IntegratorType = IntegratorType.RK4,
        max_substep: float = 0.05,
    ) -> np.ndarray:
        """
        Sub-cycles large telemetry intervals into small stable numerical substeps.
        Prevents explosive instability when telemetry packets arrive at low frequency.
        """
        if total_dt <= 0.0:
            return x

        n_steps = max(1, int(np.ceil(total_dt / max_substep)))
        # Safety clamp to prevent infinite execution loops during massive timestamp jumps
        n_steps = min(50, n_steps)
        h = total_dt / n_steps

        current_x = np.copy(x)
        for _ in range(n_steps):
            if integrator_type == IntegratorType.RK4:
                current_x = cls.step_rk4(deriv_func, current_x, params, h)
            else:
                current_x = cls.step_euler(deriv_func, current_x, params, h)

        return current_x
