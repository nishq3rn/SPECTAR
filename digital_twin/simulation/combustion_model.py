"""
Project SPECTAR - Fuel Injection & Combustion Model
Phase 4: Physics-Based Engine Simulation Foundation

Models common-rail direct fuel injection, cylinder-by-cylinder fuel delivery,
excess air ratio (Lambda), indicated thermodynamic efficiency, IMEP, and indicated torque.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from digital_twin.simulation.reference_engine import ReferenceEngineAE330


class CombustionModel:
    """Calculates fuel flow rate, excess air ratio, combustion heat release, and indicated torque."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()
        self.eta_ig_peak = 0.44  # Peak indicated gross thermal efficiency for common-rail aero diesel
        self.phi_optimal = 0.55  # Fuel/air equivalence ratio at peak efficiency (lambda ~ 1.82)
        self.k_phi = 0.65  # Parabolic curvature of efficiency drop-off

    def compute_indicated_efficiency(self, lambda_val: float) -> float:
        """Calculates indicated thermal efficiency as a function of equivalence ratio phi = 1 / lambda."""
        if lambda_val <= 0.1:
            return 0.15
        phi = 1.0 / lambda_val
        eta = self.eta_ig_peak * (1.0 - self.k_phi * (phi - self.phi_optimal) ** 2)
        return float(np.clip(eta, 0.20, self.eta_ig_peak))

    def evaluate_combustion(
        self,
        m_dot_air_kg_s: float,
        crank_rpm: float,
        throttle_pct: float,
        injector_scales: Optional[List[float]] = None,
        combustion_efficiencies: Optional[List[float]] = None,
    ) -> Dict[str, Any]:
        """
        Computes per-cylinder and total combustion states, fuel flow, lambda, and indicated torque.

        Args:
            m_dot_air_kg_s: Total mass air flow into cylinders (kg/s).
            crank_rpm: Crankshaft rotational velocity in RPM.
            throttle_pct: Throttle command (0 to 100%).
            injector_scales: List of 4 relative fuel mass delivery scales (1.0 for healthy, < 1.0 for coked nozzle).
            combustion_efficiencies: List of 4 combustion efficiency factors (1.0 for healthy, 0.0 for misfire).
        """
        if injector_scales is None:
            injector_scales = [1.0, 1.0, 1.0, 1.0]
        if combustion_efficiencies is None:
            combustion_efficiencies = [1.0, 1.0, 1.0, 1.0]

        th = np.clip(throttle_pct / 100.0, 0.0, 1.0)
        rpm = max(100.0, crank_rpm)

        # Baseline fuel injection demand per cylinder per cycle (mg/cyl/cycle)
        # Sized to achieve 67.4 mg at full load, down to ~8.0 mg at low idle
        base_u_f_mg = 8.0 + (self.engine.u_f_max_mg - 8.0) * th

        cyl_u_f_mg = [base_u_f_mg * s for s in injector_scales]
        avg_u_f_mg = float(np.mean(cyl_u_f_mg))

        # Total fuel mass flow rate (kg/s)
        # N_cyl * u_f_mg * 1e-6 * (RPM / 120 cycles_per_sec)
        m_dot_fuel_kg_s = float(sum(cyl_u_f_mg)) * 1e-6 * (rpm / 120.0)

        # Volumetric fuel flow (Liters per hour)
        # (m_dot_fuel / rho_fuel) * 3600 * 1000
        fuel_flow_lph = (m_dot_fuel_kg_s / self.engine.fuel_density_kg_m3) * 3600.0 * 1000.0

        # Excess air ratio Lambda (lambda = m_dot_air / (stoich_afr * m_dot_fuel))
        stoich_air_req = self.engine.stoichiometric_afr * max(1e-6, m_dot_fuel_kg_s)
        lambda_val = float(np.clip(m_dot_air_kg_s / stoich_air_req, 1.10, 5.0))

        # Per-cylinder lambda and power contributions
        per_cyl_air_kg_s = m_dot_air_kg_s / self.engine.num_cylinders
        cyl_lambdas = []
        cyl_torques_nm = []

        base_eta_ig = self.compute_indicated_efficiency(lambda_val)

        for i in range(self.engine.num_cylinders):
            c_fuel_kg_s = cyl_u_f_mg[i] * 1e-6 * (rpm / 120.0)
            c_lambda = per_cyl_air_kg_s / (self.engine.stoichiometric_afr * max(1e-7, c_fuel_kg_s))
            cyl_lambdas.append(float(np.clip(c_lambda, 1.0, 6.0)))

            # Cylinder indicated energy rate (Watts)
            c_energy_in = c_fuel_kg_s * self.engine.fuel_lhv_j_per_kg
            c_power_ind = c_energy_in * base_eta_ig * combustion_efficiencies[i]

            # Cylinder indicated torque (N.m)
            omega_rad_s = rpm * (2.0 * np.pi / 60.0)
            c_torque = c_power_ind / omega_rad_s
            cyl_torques_nm.append(float(c_torque))

        total_indicated_torque_nm = float(sum(cyl_torques_nm))

        # Indicated Mean Effective Pressure (IMEP) in bar
        # IMEP = (T_ind * 4 * pi) / V_d
        imep_pa = (total_indicated_torque_nm * 4.0 * np.pi) / self.engine.displacement_m3
        imep_bar = imep_pa / 100000.0

        return {
            "u_f_mg_per_cyl": avg_u_f_mg,
            "cyl_u_f_mg": cyl_u_f_mg,
            "fuel_mass_flow_kg_s": m_dot_fuel_kg_s,
            "fuel_flow_lph": fuel_flow_lph,
            "lambda_ratio": lambda_val,
            "cyl_lambdas": cyl_lambdas,
            "indicated_thermal_efficiency": base_eta_ig,
            "imep_bar": imep_bar,
            "indicated_torque_nm": total_indicated_torque_nm,
            "cyl_torques_nm": cyl_torques_nm,
        }
