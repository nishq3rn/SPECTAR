"""
PROJECT SPECTAR - Engine Power and Mechanical Efficiency Model
Calculates net brake power, indicated power, friction power, and altitude derating.
"""

import math
from typing import Tuple


class PowerModel:
    """Computes brake power, indicated power, and mechanical efficiency."""

    @staticmethod
    def calculate_power(torque_nm: float, rpm: float) -> Tuple[float, float]:
        """
        Calculates mechanical shaft power:
        P = T * omega
        Returns: (power_watts, power_kilowatts)
        """
        omega_rad_s = (2.0 * math.pi * max(0.0, rpm)) / 60.0
        p_w = max(0.0, torque_nm) * omega_rad_s
        return (float(p_w), float(p_w / 1000.0))

    @staticmethod
    def calculate_mechanical_efficiency(t_brake_nm: float, t_indicated_nm: float) -> float:
        """
        Computes mechanical efficiency:
        eta_m = T_brake / T_ind = P_brake / P_ind
        """
        if t_indicated_nm <= 1.0 or t_brake_nm <= 0.0:
            return 0.0
        return float(min(0.96, max(0.0, t_brake_nm / t_indicated_nm)))
