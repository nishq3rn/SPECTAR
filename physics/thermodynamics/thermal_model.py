"""
PROJECT SPECTAR - Multi-Node Lumped-Capacitance Thermal Network Model
Simulates structural head temperature (CHT), liquid coolant, and oil sump thermal evolution.
"""

from typing import Tuple, Dict, Any, Optional
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class ThermalNetworkModel:
    """Coupled 3-node thermal model for CHT, Coolant, and Oil states."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def calculate_derivatives(
        self,
        t_cht_c: float,
        t_coolant_c: float,
        t_oil_c: float,
        q_dot_fuel_w: float,
        t_friction_nm: float,
        rpm: float,
        ambient_temp_c: float,
        ram_air_factor: float = 1.0,
    ) -> Tuple[float, float, float]:
        """
        Calculates time derivatives [dT_cht/dt, dT_coolant/dt, dT_oil/dt] in °C/s.
        """
        omega_rad_s = (2.0 * np.pi * max(0.0, rpm)) / 60.0
        p_fric_w = max(0.0, t_friction_nm) * omega_rad_s

        # Combustion heat partition to cylinder head metal (~18% of fuel chemical energy)
        q_comb_head_w = 0.18 * max(0.0, q_dot_fuel_w)

        # Heat transfer from cylinder head to coolant jacket
        q_head_to_coolant_w = self.params.head_to_coolant_conductance_w_k * (t_cht_c - t_coolant_c)

        # Oil heating from mechanical friction and piston underside cooling
        q_fric_oil_w = (0.75 * p_fric_w) + (0.04 * q_dot_fuel_w)

        # Oil cooler heat transfer to engine coolant
        q_oil_to_coolant_w = self.params.oil_to_coolant_conductance_w_k * (t_oil_c - t_coolant_c)

        # Radiator heat rejection to ambient airstream
        # Thermostat opens progressively between 80 °C and 90 °C
        thermostat_open = max(0.05, min(1.0, (t_coolant_c - 75.0) / 15.0))
        u_rad = self.params.radiator_heat_transfer_coeff * ram_air_factor
        q_rad_out_w = thermostat_open * (u_rad * self.params.radiator_area_m2 * 20.0) * (t_coolant_c - ambient_temp_c)

        # Convective heat loss from engine block exterior to nacelle air
        q_block_loss_w = 15.0 * (t_coolant_c - ambient_temp_c)

        # Thermal ODEs
        # 1. Cylinder Head: C_head * dT_cht/dt = Q_comb - Q_head_to_coolant
        dt_cht_dt = (q_comb_head_w - q_head_to_coolant_w) / self.params.head_capacitance_j_k

        # 2. Coolant Jacket: C_cool * dT_cool/dt = Q_head_to_cool + Q_oil_to_cool - Q_rad - Q_block
        dt_coolant_dt = (q_head_to_coolant_w + q_oil_to_coolant_w - q_rad_out_w - q_block_loss_w) / self.params.coolant_capacitance_j_k

        # 3. Oil Sump: C_oil * dT_oil/dt = Q_fric_oil - Q_oil_to_cool
        dt_oil_dt = (q_fric_oil_w - q_oil_to_coolant_w) / self.params.oil_capacitance_j_k

        # Safeguards on extreme temperature rates
        dt_cht_dt = float(np.clip(dt_cht_dt, -5.0, 5.0))
        dt_coolant_dt = float(np.clip(dt_coolant_dt, -3.0, 3.0))
        dt_oil_dt = float(np.clip(dt_oil_dt, -3.0, 3.0))

        return (dt_cht_dt, dt_coolant_dt, dt_oil_dt)

    def calculate_oil_pressure(self, rpm: float, oil_temp_c: float) -> float:
        """
        Estimates gallery oil delivery pressure from positive displacement pump:
        P_oil = min(P_relief, k_pump * (RPM / 1000) * visc_ratio)
        """
        if rpm <= 50.0:
            return 0.0

        # Dynamic viscosity approximation relative to 90 °C
        visc_factor = max(0.65, min(2.5, 1.0 + (90.0 - oil_temp_c) / 60.0))
        # Gear pump base delivery
        raw_pressure = 1.35 * (rpm / 1000.0) * visc_factor

        # Relief valve opens at 5.5 - 6.0 bar
        p_oil_bar = min(self.params.max_oil_pressure_cold_bar, raw_pressure)
        return float(max(0.0, p_oil_bar))

    def calculate_exhaust_gas_temperature(
        self,
        q_dot_fuel_w: float,
        m_dot_air_kg_s: float,
        ambient_temp_c: float,
    ) -> float:
        """Estimates turbine inlet exhaust gas temperature (EGT)."""
        if q_dot_fuel_w <= 10.0 or m_dot_air_kg_s <= 1e-4:
            return float(ambient_temp_c)

        # In diesel combustion, EGT is primarily driven by fuel/air ratio (equivalence ratio phi)
        # Cp_exh ~ 1150 J/(kg*K)
        cp_exh = 1150.0
        # ~35% of fuel chemical energy leaves in exhaust enthalpy
        q_exh_w = 0.35 * q_dot_fuel_w
        delta_t_egt = q_exh_w / max(0.01, m_dot_air_kg_s * cp_exh)

        egt_c = ambient_temp_c + delta_t_egt
        return float(np.clip(egt_c, ambient_temp_c, self.params.max_egt_c))
