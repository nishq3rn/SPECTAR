"""
PROJECT SPECTAR - Mechanical Losses & Internal Friction Model
Evaluates hydrodynamic friction, piston ring viscous shear, and pumping work.
"""

from typing import Optional, Tuple
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class MechanicalLossesModel:
    """Millington & Hartles diesel friction and pumping loss formulation."""

    def __init__(
        self,
        params: Optional[EngineParameters] = None,
        c0_base: float = 0.40,
        c1_pmax: float = 0.0055,
        c2_sp: float = 0.085,
        c3_sp2: float = 0.012,
    ):
        self.params = params or EngineParameters()
        self.c0 = c0_base
        self.c1 = c1_pmax
        self.c2 = c2_sp
        self.c3 = c3_sp2

    def calculate_losses(
        self,
        rpm: float,
        p_max_bar: float,
        map_bar: float,
        oil_temp_c: float = 90.0,
    ) -> Tuple[float, float, float]:
        """
        Calculates:
        1. FMEP (bar) via Millington & Hartles
        2. PMEP (bar) pumping losses
        3. Total Friction Torque: T_fric = V_d * (FMEP + PMEP) / (4 * pi) (N*m)
        Returns: (t_friction_nm, fmep_bar, pmep_bar)
        """
        if rpm <= 1.0:
            return (0.0, 0.0, 0.0)

        sp = self.params.get_mean_piston_speed(rpm)

        # Cold oil viscosity penalty factor on hydrodynamic base friction C0
        # Reference oil temp is 90 °C
        visc_factor = 1.0 + max(0.0, (90.0 - oil_temp_c) / 45.0)

        fmep_hydro = (self.c0 * visc_factor) + (self.c2 * sp) + (self.c3 * (sp ** 2))
        fmep_load = self.c1 * p_max_bar
        fmep_total = fmep_hydro + fmep_load

        # PMEP: In turbocharged diesel, P_exh is typically 1.15 to 1.35 * P_im
        # PMEP is proportional to the difference between exhaust backpressure and boost
        p_exh_bar = 1.20 * map_bar
        pmep = max(0.05, 0.40 * (p_exh_bar - map_bar))

        total_mep_bar = fmep_total + pmep
        total_mep_pa = total_mep_bar * 100000.0

        # T_fric = (V_d * MEP) / (4 * pi)
        t_fric_nm = (self.params.displacement_m3 * total_mep_pa) / (4.0 * np.pi)

        return (float(t_fric_nm), float(fmep_total), float(pmep))
