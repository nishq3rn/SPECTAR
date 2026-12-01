"""
PROJECT SPECTAR - Cylinder Air Mass Flow & Volumetric Efficiency Model
Calculates in-cylinder air ingestion using certified displacement and speed-density theory.
"""

from typing import Optional
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class AirflowModel:
    """Calculates cylinder induction air mass flow and volumetric efficiency."""

    def __init__(
        self,
        params: Optional[EngineParameters] = None,
        r_air_j_kg_k: float = 287.05,
    ):
        self.params = params or EngineParameters()
        self.r_air_j_kg_k = r_air_j_kg_k

    def calculate_volumetric_efficiency(
        self,
        rpm: float,
        map_bar: float = 1.013,
        manifold_pressure_bar: Optional[float] = None,
    ) -> float:
        """
        Computes 4-valve turbocharged diesel volumetric efficiency.
        Peak volumetric efficiency (~0.92) occurs near peak torque (2400-3000 RPM).
        """
        eff_map = manifold_pressure_bar if manifold_pressure_bar is not None else map_bar
        rpm_ratio = max(0.2, min(1.2, rpm / 3880.0))
        # Quadratic bell curve for valve breathing dynamics
        eta_speed = 0.82 + 0.18 * math_sin_profile(rpm_ratio)
        # Pressure tuning: slight increase with higher density
        eta_press = 0.96 + 0.04 * min(1.0, eff_map / 2.5)
        eta_v = eta_speed * eta_press
        return float(np.clip(eta_v, 0.70, 0.96))

    def calculate_cylinder_air_mass_flow(
        self,
        rpm: float,
        manifold_pressure_bar: float,
        intake_temp_k: float,
    ) -> float:
        """
        Speed-Density Formulation for 4-Stroke Engine:
        m_dot_air = eta_vol * rho_intake * (V_displacement * N / 120)
        Where:
        - V_d is total displacement in m3 (0.001991 m3)
        - N is RPM (intake strokes occur once per two crank revolutions -> N/120)
        - rho_intake = P_im / (R * T_im)
        """
        if rpm <= 0.0 or manifold_pressure_bar <= 0.0:
            return 0.0

        p_im_pa = manifold_pressure_bar * 100000.0
        t_im_k = max(220.0, min(400.0, intake_temp_k))
        rho_intake = p_im_pa / (self.r_air_j_kg_k * t_im_k)

        eta_v = self.calculate_volumetric_efficiency(rpm, manifold_pressure_bar)
        swept_volume_per_second = (self.params.displacement_m3 * rpm) / 120.0

        m_dot_air = eta_v * rho_intake * swept_volume_per_second
        return float(max(0.0, m_dot_air))


def math_sin_profile(ratio: float) -> float:
    """Helper bell-curve shape for volumetric efficiency peak."""
    import math
    # Peaks around ratio = 0.65 to 0.75 (approx 2500-2900 RPM)
    return math.sin(math.pi * min(1.0, max(0.0, (ratio - 0.2) / 0.8)))
