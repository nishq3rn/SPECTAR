"""
Project SPECTAR - Intake and Air-Charge Induction Model
Phase 4: Physics-Based Engine Simulation Foundation

Models intake air induction, air cleaner restriction, turbocharger compressor boosting,
charge air cooler (intercooler) effectiveness, volumetric efficiency, and speed-density mass air flow.
"""

from typing import Dict, Any, Optional
import numpy as np
from digital_twin.simulation.reference_engine import ReferenceEngineAE330


class IntakeModel:
    """Solves compressor pressure ratio, intercooler heat rejection, volumetric efficiency, and mass air flow."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()
        self.gamma_air = 1.40
        self.r_air = 287.058  # J/(kg*K)
        self.eta_compressor = 0.72  # Isentropic efficiency of compressor wheel
        self.cac_effectiveness = 0.80  # Charge Air Cooler (Intercooler) thermal effectiveness
        self.cac_dp_ratio = 0.05  # Intercooler pressure drop ratio (5% of inlet pressure)

    def compute_volumetric_efficiency(self, p_im_pa: float, crank_rpm: float) -> float:
        """
        Calculates volumetric efficiency using parametric Wahlstrom & Eriksson (2011) model:
        eta_vol = c1 * sqrt(p_im) + c2 * sqrt(omega) + c3
        """
        omega_rad_s = crank_rpm * (2.0 * np.pi / 60.0)
        c1, c2, c3 = self.engine.c_vol
        eta = c1 * np.sqrt(max(0.1e5, p_im_pa)) + c2 * np.sqrt(max(10.0, omega_rad_s)) + c3
        return float(np.clip(eta, 0.50, self.engine.eta_vol_max))

    def evaluate_induction(
        self,
        ambient_state: Dict[str, float],
        crank_rpm: float,
        throttle_pct: float,
        intake_restriction_bar: float = 0.0,
        intercooler_fouling_factor: float = 0.0,
    ) -> Dict[str, float]:
        """
        Computes intake manifold state, turbo boost, temperatures, and mass air flow.

        Args:
            ambient_state: Output from ISAAtmosphereModel.
            crank_rpm: Engine crankshaft rotational speed in RPM.
            throttle_pct: Pilot / FADEC throttle lever command (0.0 to 100.0%).
            intake_restriction_bar: Additional pressure loss from air filter clogging (bar).
            intercooler_fouling_factor: Degradation in intercooler effectiveness (0.0 to 1.0).
        """
        p_amb_pa = ambient_state["ambient_pressure_pa"]
        t_amb_k = ambient_state["ambient_temp_k"]
        altitude_m = ambient_state["altitude_m"]

        # 1. Intake filter pressure drop
        dp_filter_pa = intake_restriction_bar * 100000.0 + 1500.0  # Base clean filter drop 1.5 kPa
        p_comp_in_pa = max(0.2e5, p_amb_pa - dp_filter_pa)

        # 2. Turbocharger Boost Regulation (Austro AE330 FADEC target)
        # Sized to hold 3.10 bar MAP up to critical altitude (11,000 ft / 3,352 m)
        # Below 1500 RPM, turbo is spooled down, MAP is approximately naturally aspirated
        rpm_ratio = np.clip((crank_rpm - self.engine.idle_rpm) / (self.engine.takeoff_rpm - self.engine.idle_rpm), 0.0, 1.0)
        th_ratio = np.clip(throttle_pct / 100.0, 0.0, 1.0)

        critical_alt_m = 3352.0  # 11,000 ft critical altitude
        alt_lapse_factor = 1.0 if altitude_m <= critical_alt_m else np.exp(-(altitude_m - critical_alt_m) / 7500.0)

        # Target full-boost manifold absolute pressure is 3.10 bar at 100% throttle
        target_map_bar = 1.0 + (2.10 * th_ratio * (rpm_ratio ** 0.5)) * alt_lapse_factor
        p_im_target_pa = target_map_bar * 100000.0

        # Account for CAC drop to determine compressor outlet pressure
        cac_eff = max(0.2, self.cac_effectiveness * (1.0 - intercooler_fouling_factor))
        p_comp_out_req_pa = p_im_target_pa / (1.0 - self.cac_dp_ratio)

        # Compressor pressure ratio limited by aerodynamic choking and maximum rotor speed
        pi_c_max = 3.25
        pi_c = min(pi_c_max, max(1.0, p_comp_out_req_pa / p_comp_in_pa))
        p_comp_out_pa = p_comp_in_pa * pi_c

        # 3. Compressor discharge temperature
        # T_out = T_in * [1 + (pi_c^((gamma-1)/gamma) - 1) / eta_c]
        t_comp_out_k = t_amb_k * (1.0 + (pi_c ** ((self.gamma_air - 1.0) / self.gamma_air) - 1.0) / self.eta_compressor)

        # 4. Charge Air Cooler (Intercooler) temperature reduction
        # T_im = T_comp_out - cac_eff * (T_comp_out - T_amb)
        t_im_k = t_comp_out_k - cac_eff * (t_comp_out_k - t_amb_k)
        t_im_c = t_im_k - 273.15

        # Manifold pressure after CAC
        p_im_pa = p_comp_out_pa * (1.0 - self.cac_dp_ratio)
        p_im_bar = p_im_pa / 100000.0

        # 5. Intake manifold density and volumetric efficiency
        rho_im = p_im_pa / (self.r_air * t_im_k)
        eta_vol = self.compute_volumetric_efficiency(p_im_pa, crank_rpm)

        # 6. Mass Air Flow (MAF) via Speed-Density Equation
        # For a 4-stroke engine, displacement volume fills every 2 revolutions:
        # m_dot_air = rho_im * (V_d * N / 120) * eta_vol
        m_dot_air_kg_s = rho_im * (self.engine.displacement_m3 * crank_rpm / 120.0) * eta_vol

        # Turbocharger rotor speed estimate (reaches ~140,000 RPM at takeoff, max 170,000 RPM)
        turbo_speed_rpm = 40000.0 + 100000.0 * (pi_c - 1.0) / 2.10

        return {
            "p_comp_in_pa": p_comp_in_pa,
            "p_comp_out_pa": p_comp_out_pa,
            "compressor_pressure_ratio": pi_c,
            "t_comp_out_k": t_comp_out_k,
            "t_comp_out_c": t_comp_out_k - 273.15,
            "manifold_pressure_pa": p_im_pa,
            "manifold_pressure_bar": p_im_bar,
            "manifold_temp_k": t_im_k,
            "manifold_temp_c": t_im_c,
            "manifold_density_kg_m3": rho_im,
            "volumetric_efficiency": eta_vol,
            "mass_air_flow_kg_s": m_dot_air_kg_s,
            "turbo_speed_rpm": turbo_speed_rpm,
        }
