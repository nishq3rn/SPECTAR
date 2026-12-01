"""
PROJECT SPECTAR - Rotational Dynamics & Crankshaft Angular Acceleration Model
Implements Newton's Second Law for rotating engine-propeller assembly.
"""

import math
from typing import Optional, Tuple
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class RotationalDynamicsModel:
    """Computes crankshaft angular acceleration domega/dt and torque balances."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()
        self.j_eff = self.params.total_effective_inertia_kg_m2
        # Propeller diameter 1.90 m (MTV-6-R-C/CF 190-69)
        self.prop_diameter_m: float = 1.90
        # Propeller power coefficient baseline
        self.cp_baseline: float = 0.082

    @staticmethod
    def rpm_to_rad_s(rpm: float) -> float:
        """Converts rotational speed in RPM to angular velocity in rad/s."""
        return (2.0 * math.pi * max(0.0, rpm)) / 60.0

    @staticmethod
    def rad_s_to_rpm(omega_rad_s: float) -> float:
        """Converts angular velocity in rad/s to rotational speed in RPM."""
        return (60.0 * max(0.0, omega_rad_s)) / (2.0 * math.pi)

    def calculate_propeller_load_torque(
        self,
        rpm: float,
        air_density_kg_m3: float = 1.225,
        pitch_factor: float = 1.0,
    ) -> float:
        """
        Calculates propeller resisting torque reflected onto the engine crankshaft:
        P_prop = C_p * rho * n_prop^3 * D^5
        T_prop = P_prop / omega_prop
        T_engine_load = T_prop / gearbox_ratio
        """
        if rpm <= 10.0:
            return 0.0

        n_prop_rev_s = (rpm / 60.0) / self.params.gearbox_ratio
        omega_prop_rad_s = 2.0 * math.pi * n_prop_rev_s

        cp = self.cp_baseline * max(0.4, min(1.8, pitch_factor))
        p_prop_w = cp * air_density_kg_m3 * (n_prop_rev_s ** 3) * (self.prop_diameter_m ** 5)

        t_prop_shaft_nm = p_prop_w / max(1.0, omega_prop_rad_s)
        # Reflected through gearbox: T_crank = T_prop / i
        t_crank_load_nm = t_prop_shaft_nm / self.params.gearbox_ratio
        return float(max(0.0, t_crank_load_nm))

    def calculate_angular_acceleration(
        self,
        t_indicated_nm: float,
        t_friction_nm: float,
        t_load_nm: float,
    ) -> float:
        """
        Computes net angular acceleration:
        domega/dt = (T_ind - T_fric - T_load) / J_eff (rad/s^2)
        """
        net_torque = t_indicated_nm - t_friction_nm - t_load_nm
        domega_dt = net_torque / max(0.05, self.j_eff)
        # Clamp acceleration to physically plausible values for 4-cylinder engine
        return float(np.clip(domega_dt, -250.0, 250.0))
