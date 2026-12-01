"""
PROJECT SPECTAR - Fuel Energy & Thermodynamic Efficiency Subsystem
Evaluates chemical fuel heat release, Brake Specific Fuel Consumption (BSFC), and thermal efficiency.
"""

from typing import Optional, Tuple
from physics.engine.engine_parameters import EngineParameters


class FuelEnergyModel:
    """Calculates chemical heat input, thermal efficiency, and BSFC."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def calculate_fuel_heat_release_rate(self, m_dot_fuel_kg_s: float) -> float:
        """
        Calculates gross chemical energy release rate:
        Q_dot_fuel = m_dot_fuel * LHV (Watts)
        """
        return max(0.0, m_dot_fuel_kg_s) * self.params.lhv_j_kg

    def calculate_efficiency_and_bsfc(
        self,
        brake_power_w: float,
        m_dot_fuel_kg_s: float,
    ) -> Tuple[float, float]:
        """
        Computes:
        1. Brake Thermal Efficiency: eta_th = P_brake / (m_dot_fuel * LHV)
        2. Brake Specific Fuel Consumption: BSFC = (m_dot_fuel * 3600 * 1000) / P_brake_kW (g/kWh)
        Returns: (thermal_efficiency, bsfc_g_kwh)
        """
        p_w = max(0.0, brake_power_w)
        q_dot_j_s = self.calculate_fuel_heat_release_rate(m_dot_fuel_kg_s)

        if q_dot_j_s <= 1.0 or p_w <= 10.0:
            return (0.0, 999.0)

        eta_th = p_w / q_dot_j_s
        p_kw = p_w / 1000.0
        # g/(kW*h)
        bsfc = (m_dot_fuel_kg_s * 3600.0 * 1000.0) / p_kw
        return (float(min(0.55, eta_th)), float(min(1200.0, bsfc)))
