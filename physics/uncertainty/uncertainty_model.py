"""
PROJECT SPECTAR - Model Uncertainty Propagation Engine
Quantifies first-order Taylor series error propagation across physical states.
"""

from typing import Dict, Any, Tuple
import numpy as np


class UncertaintyModel:
    """Computes dynamic variance and confidence bounds for digital twin estimates."""

    # Baseline measurement transducer variances (sigma^2)
    SENSOR_VARIANCES: Dict[str, float] = {
        "engine_speed_rpm": 25.0,        # 5 RPM standard deviation
        "manifold_pressure_bar": 0.0004, # 0.02 bar std
        "oil_pressure_bar": 0.01,        # 0.1 bar std
        "coolant_temp_c": 1.0,           # 1.0 °C std
        "oil_temp_c": 2.25,              # 1.5 °C std
        "cht_c": 9.0,                    # 3.0 °C std
        "egt_c": 100.0,                  # 10.0 °C std
        "fuel_flow_lph": 0.25,           # 0.5 L/h std
    }

    @classmethod
    def calculate_power_uncertainty(
        cls,
        torque_nm: float,
        rpm: float,
        torque_std_nm: float = 12.0,
    ) -> Tuple[float, float, float]:
        """
        Calculates 1-sigma uncertainty on brake power P = T * omega:
        sigma_P^2 = (omega)^2 * sigma_T^2 + (T * 2*pi/60)^2 * sigma_N^2
        Returns: (power_kw, sigma_power_kw, confidence_interval_95_kw)
        """
        omega = (2.0 * np.pi * max(0.0, rpm)) / 60.0
        p_w = torque_nm * omega

        sigma_n = np.sqrt(cls.SENSOR_VARIANCES.get("engine_speed_rpm", 25.0))
        var_p = (omega ** 2) * (torque_std_nm ** 2) + ((torque_nm * 2.0 * np.pi / 60.0) ** 2) * (sigma_n ** 2)

        sigma_p_w = float(np.sqrt(var_p))
        sigma_p_kw = sigma_p_w / 1000.0
        ci_95_kw = 1.96 * sigma_p_kw

        return (float(p_w / 1000.0), round(sigma_p_kw, 2), round(ci_95_kw, 2))
