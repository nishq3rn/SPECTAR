"""
PROJECT SPECTAR - Combustion Indicated Torque & Cylinder Work Model
Calculates gross thermodynamic indicated work, IMEP, and crankshaft combustion torque.
"""

import math
from typing import Optional, Tuple
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class TorqueModel:
    """Computes indicated mean effective pressure (IMEP) and indicated torque."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def calculate_indicated_torque(
        self,
        m_dot_fuel_kg_s: float,
        rpm: float,
        map_bar: float,
        air_fuel_ratio: float = 24.0,
    ) -> Tuple[float, float, float]:
        """
        Computes:
        1. Indicated Thermal Efficiency: eta_ind (typically 0.40 - 0.46 for high-pressure CRDI diesel)
        2. Indicated Mean Effective Pressure: IMEP (bar)
        3. Indicated Torque: T_ind = (V_d * IMEP) / (4 * pi) (N*m)
        Returns: (t_indicated_nm, imep_bar, p_max_bar)
        """
        if rpm <= 10.0 or m_dot_fuel_kg_s <= 1e-6:
            return (0.0, 0.0, float(map_bar))

        # Indicated efficiency drops slightly at very rich mixtures (smoke limit)
        lambda_val = air_fuel_ratio / self.params.stoich_afr
        if lambda_val >= 1.5:
            eta_ind = 0.445
        elif lambda_val >= 1.2:
            eta_ind = 0.420
        else:
            eta_ind = 0.360  # Fuel rich / incomplete combustion

        # Cycle fuel energy per revolution
        # Power_ind = m_dot_fuel * LHV * eta_ind
        power_ind_w = m_dot_fuel_kg_s * self.params.lhv_j_kg * eta_ind
        omega_rad_s = (2.0 * math.pi * rpm) / 60.0

        t_ind_nm = power_ind_w / max(1.0, omega_rad_s)

        # IMEP in Pa: T_ind = (V_d * IMEP) / (4 * pi) -> IMEP = (4 * pi * T_ind) / V_d
        imep_pa = (4.0 * math.pi * t_ind_nm) / self.params.displacement_m3
        imep_bar = imep_pa / 100000.0

        # Peak cylinder pressure correlation: P_max ~ compression pressure + combustion pressure rise
        p_comp_bar = map_bar * (self.params.compression_ratio ** 1.34)
        p_rise_bar = 3.8 * imep_bar
        p_max_bar = min(180.0, p_comp_bar + p_rise_bar)

        return (float(t_ind_nm), float(imep_bar), float(p_max_bar))

    def get_certified_torque_limit(self, rpm: float) -> float:
        """Returns certified maximum torque boundary from Austro AE330 envelope."""
        if rpm < 1000.0:
            return 120.0
        elif rpm <= 2400.0:
            # Rises up to peak torque ~388 N*m
            ratio = (rpm - 1000.0) / 1400.0
            return 120.0 + 268.0 * ratio
        elif rpm <= 3880.0:
            # Constant peak torque plateau
            return 388.0
        else:
            return max(325.0, 388.0 - 0.25 * (rpm - 3880.0))
