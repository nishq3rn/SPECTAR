"""
Project SPECTAR - Thermal Capacitance & Heat Rejection Model
Phase 4: Physics-Based Engine Simulation Foundation

Models transient thermodynamic states with physically plausible thermal inertia:
Exhaust Gas Temperature (EGT), Cylinder Head Temperature (CHT), Liquid Coolant Temperature,
and Sump Lubrication Oil Temperature.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from digital_twin.simulation.reference_engine import ReferenceEngineAE330


class ThermalModel:
    """Solves differential heat transfer equations for engine structural and fluid thermal states."""

    def __init__(self, engine: Optional[ReferenceEngineAE330] = None):
        self.engine = engine or ReferenceEngineAE330()

        # Thermal heat transfer conductances (Watts per Kelvin)
        self.k_comb_to_head = 45.0  # Base gas-to-metal heat transfer conductance
        self.k_head_to_coolant = 280.0  # Metal-to-coolant heat jacket conductance
        self.k_fric_to_oil = 0.65  # Fraction of mechanical friction entering lubrication oil
        self.k_oil_to_coolant = 120.0  # Oil-to-coolant heat exchanger conductance

        # Radiator parameters
        self.radiator_frontal_area_m2 = 0.12  # MALE UAV cowl radiator opening
        self.base_radiator_effectiveness = 0.75  # Clean heat exchanger effectiveness

    def compute_steady_egt(
        self,
        t_im_k: float,
        lambda_val: float,
        p_brake_kw: float,
        cyl_lambdas: Optional[List[float]] = None,
        combustion_efficiencies: Optional[List[float]] = None,
    ) -> Dict[str, Any]:
        """
        Estimates exhaust gas temperature ahead of turbine based on combustion enthalpy.
        In a diesel, as lambda drops towards 1.4 (richer), EGT rises sharply;
        at light load (lambda > 3.0), EGT falls towards 400 °C.
        When a cylinder misfires, chemical energy release collapses and its EGT drops towards manifold temp.
        """
        if cyl_lambdas is None:
            cyl_lambdas = [lambda_val] * self.engine.num_cylinders
        if combustion_efficiencies is None:
            combustion_efficiencies = [1.0] * self.engine.num_cylinders

        cyl_egts_k = []
        for i, c_lam in enumerate(cyl_lambdas):
            phi = 1.0 / max(1.1, c_lam)
            eff_comb = combustion_efficiencies[i]
            delta_t_comb = (550.0 + 950.0 * (phi - 0.25)) * eff_comb
            # Scale slightly with brake power
            t_egt_k = t_im_k + delta_t_comb * np.clip(p_brake_kw / 132.0, 0.35, 1.0)
            cyl_egts_k.append(float(t_egt_k))

        avg_egt_k = float(np.mean(cyl_egts_k))

        return {
            "avg_egt_k": avg_egt_k,
            "avg_egt_c": avg_egt_k - 273.15,
            "cyl_egt_k": cyl_egts_k,
            "cyl_egt_c": [t - 273.15 for t in cyl_egts_k],
        }

    def compute_thermal_derivatives(
        self,
        t_cht_k: float,
        t_cool_k: float,
        t_oil_k: float,
        t_amb_k: float,
        airspeed_mps: float,
        air_density_kg_m3: float,
        p_brake_kw: float,
        p_fric_w: float,
        avg_egt_k: float,
        radiator_fouling_factor: float = 0.0,
        coolant_leak_factor: float = 0.0,
    ) -> Dict[str, float]:
        """
        Calculates time derivatives [d(T_cht)/dt, d(T_cool)/dt, d(T_oil)/dt] in K/s.

        Args:
            t_cht_k: Current cylinder head temperature in Kelvin.
            t_cool_k: Current coolant temperature in Kelvin.
            t_oil_k: Current oil temperature in Kelvin.
            t_amb_k: Ambient temperature in Kelvin.
            airspeed_mps: True airspeed of aircraft (m/s).
            air_density_kg_m3: Ambient air density (kg/m^3).
            p_brake_kw: Current brake power output (kW).
            p_fric_w: Current mechanical friction loss power (Watts).
            avg_egt_k: Current exhaust gas temperature (Kelvin).
            radiator_fouling_factor: Fraction of radiator clogged (0.0 to 1.0).
            coolant_leak_factor: Fraction of coolant lost (0.0 to 1.0).
        """
        # 1. Cylinder Head Heat Balance
        # Heat from combustion into head metal scales with load and combustion temperature
        load_scale = np.clip(p_brake_kw / self.engine.takeoff_power_w * 1000.0, 0.1, 1.1)
        q_comb_to_head_w = self.k_comb_to_head * load_scale * max(0.0, avg_egt_k - t_cht_k)

        # Heat from head metal into coolant jacket
        effective_coolant_mass = max(0.5, self.engine.coolant_mass_kg * (1.0 - coolant_leak_factor))
        cool_conductance = self.k_head_to_coolant * (effective_coolant_mass / self.engine.coolant_mass_kg)
        q_head_to_cool_w = cool_conductance * (t_cht_k - t_cool_k)

        # Net CHT derivative: dT_cht/dt = (Q_in - Q_out) / (M_head * c_p)
        c_head_total = self.engine.head_mass_kg * self.engine.head_cp_j_per_kg_k
        d_cht_dt = (q_comb_to_head_w - q_head_to_cool_w) / c_head_total

        # 2. Coolant System Heat Balance
        # Ram airflow through radiator duct: m_dot_air = rho * A * V
        v_ram = max(5.0, airspeed_mps)  # Minimum prop-wash flow even on ground
        m_dot_ram_kg_s = air_density_kg_m3 * self.radiator_frontal_area_m2 * v_ram

        # Heat rejection from radiator to ambient air
        rad_eff = max(0.1, self.base_radiator_effectiveness * (1.0 - radiator_fouling_factor))
        c_p_air = 1005.0  # J/(kg*K)
        # Thermostat modulation: restricts flow below 80 C (353.15 K) to prevent overcooling
        thermostat_open = float(np.clip((t_cool_k - 348.15) / 10.0, 0.05, 1.0))

        q_rad_w = thermostat_open * rad_eff * m_dot_ram_kg_s * c_p_air * max(0.0, t_cool_k - t_amb_k)

        # Net Coolant derivative: dT_cool/dt = (Q_in - Q_out) / (M_cool * c_p)
        c_cool_total = effective_coolant_mass * self.engine.coolant_cp_j_per_kg_k
        d_cool_dt = (q_head_to_cool_w - q_rad_w) / c_cool_total

        # 3. Lubrication Oil Heat Balance
        # Heat input from bearing/piston friction
        q_fric_to_oil_w = self.k_fric_to_oil * p_fric_w

        # Heat rejected to coolant through oil-water heat exchanger
        q_oil_cooler_w = self.k_oil_to_coolant * (t_oil_k - t_cool_k)

        # Net Oil derivative: dT_oil/dt = (Q_in - Q_out) / (M_oil * c_p)
        c_oil_total = self.engine.oil_mass_kg * self.engine.oil_cp_j_per_kg_k
        d_oil_dt = (q_fric_to_oil_w - q_oil_cooler_w) / c_oil_total

        return {
            "d_cht_dt_k_per_s": float(d_cht_dt),
            "d_cool_dt_k_per_s": float(d_cool_dt),
            "d_oil_dt_k_per_s": float(d_oil_dt),
            "q_comb_to_head_w": float(q_comb_to_head_w),
            "q_head_to_cool_w": float(q_head_to_cool_w),
            "q_rad_w": float(q_rad_w),
            "q_fric_to_oil_w": float(q_fric_to_oil_w),
        }
