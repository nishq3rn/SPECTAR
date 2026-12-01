"""
PROJECT SPECTAR - Intake Manifold Pressure Model
Simulates manifold filling dynamics, turbocharger boost delivery, and charge air pressure.
"""

from typing import Dict, Any, Optional
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class ManifoldPressureModel:
    """Computes manifold filling dynamics and boost pressure generation."""

    def __init__(
        self,
        params: Optional[EngineParameters] = None,
        manifold_volume_m3: float = 0.0035,
        r_air_j_kg_k: float = 287.05,
    ):
        self.params = params or EngineParameters()
        self.manifold_volume_m3 = manifold_volume_m3
        self.r_air_j_kg_k = r_air_j_kg_k

    def calculate_compressor_flow(
        self,
        throttle_pct: float,
        rpm: float,
        turbo_spool_ratio: float,
        ambient_pressure_bar: float,
    ) -> float:
        """
        Estimates air mass delivery rate from compressor into intercooler and manifold.
        Full throttle at rated RPM delivers approx 0.185 kg/s of compressed air.
        """
        th_norm = max(0.0, min(100.0, throttle_pct)) / 100.0
        rpm_norm = max(0.0, min(4200.0, rpm)) / 3880.0
        spool = max(0.0, min(1.0, turbo_spool_ratio))

        # Base aspirated flow plus turbocharger boost multiplication
        base_flow = 0.015 * rpm_norm  # Idle approx 0.015 kg/s
        max_boost_flow = 0.170 * (th_norm ** 1.2) * (rpm_norm ** 0.8) * spool

        total_flow = (base_flow + max_boost_flow) * (ambient_pressure_bar / 1.01325)
        return float(np.clip(total_flow, 0.005, 0.280))

    def calculate_manifold_pressure_derivative(
        self,
        current_map_bar: float,
        intake_temp_k: float,
        m_dot_comp: float,
        m_dot_cyl: float,
    ) -> float:
        """
        Evaluates dp_im/dt via manifold mass conservation:
        dp_im/dt = (R * T_im / V_im) * (m_dot_in - m_dot_out)
        Returns derivative in bar/s.
        """
        t_im = max(220.0, min(380.0, intake_temp_k))
        # dP/dt in Pascals per second
        dp_dt_pa = (self.r_air_j_kg_k * t_im / self.manifold_volume_m3) * (m_dot_comp - m_dot_cyl)
        # Convert to bar/s (1 bar = 100,000 Pa)
        return float(dp_dt_pa / 100000.0)

    def calculate_steady_state_map(
        self,
        throttle_pct: float,
        rpm: float,
        ambient_pressure_bar: float,
    ) -> float:
        """Computes quasi-steady expected MAP for residual comparison."""
        th = max(0.0, min(100.0, throttle_pct)) / 100.0
        rpm_ratio = max(0.0, min(1.15, rpm / 3880.0))

        # At idle, MAP ~ P_amb. At takeoff (100% th, 3880 RPM), MAP reaches 2.85 bar.
        boost_gain = 1.837 * (th ** 1.3) * (rpm_ratio ** 0.9)
        expected_map = ambient_pressure_bar * (1.0 + boost_gain)
        # Intercooler pressure drop
        expected_map -= 0.04 * th
        return float(np.clip(expected_map, 0.90, self.params.max_manifold_pressure_bar))
