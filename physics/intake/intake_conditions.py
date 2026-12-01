"""
PROJECT SPECTAR - Intake Conditions & Intercooler Thermodynamics
Calculates compressor discharge heating and intercooler charge air cooling.
"""

from typing import Tuple


class IntakeConditions:
    """Evaluates compressor discharge temperature and charge air cooler performance."""

    GAMMA_AIR: float = 1.40
    COMPRESSOR_ETA_ISENTROPIC: float = 0.74
    INTERCOOLER_EFFECTIVENESS: float = 0.82

    @classmethod
    def calculate_intake_temperature(
        cls,
        ambient_temp_k: float,
        ambient_pressure_bar: float,
        manifold_pressure_bar: float,
    ) -> Tuple[float, float]:
        """
        Calculates:
        1. Compressor discharge temperature: T_comp = T_amb * (1 + (PR^((gamma-1)/gamma) - 1)/eta_is)
        2. Post-intercooler temperature: T_im = T_comp - epsilon_cac * (T_comp - T_amb)
        Returns: (t_intake_k, t_intake_c)
        """
        pr = max(1.0, manifold_pressure_bar / max(0.20, ambient_pressure_bar))

        exp = (cls.GAMMA_AIR - 1.0) / cls.GAMMA_AIR
        ideal_pr_term = (pr ** exp) - 1.0
        t_comp_discharge_k = ambient_temp_k * (1.0 + (ideal_pr_term / cls.COMPRESSOR_ETA_ISENTROPIC))

        # Intercooler heat extraction
        t_im_k = t_comp_discharge_k - cls.INTERCOOLER_EFFECTIVENESS * (t_comp_discharge_k - ambient_temp_k)
        t_im_k = max(ambient_temp_k, min(370.0, t_im_k))

        return (t_im_k, t_im_k - 273.15)
