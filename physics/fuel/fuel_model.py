"""
PROJECT SPECTAR - Fuel System & Common-Rail Injection Model
Computes fuel mass delivery, fuel density variation, and fuel-air equivalence ratios.
"""

from typing import Optional, Tuple
import numpy as np
from physics.engine.engine_parameters import EngineParameters


class FuelSystemModel:
    """Manages common-rail fuel metering and equivalence ratio tracking."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def volumetric_to_mass_flow(
        self,
        fuel_flow_lph: float,
        fuel_temp_c: float = 20.0,
        density_kg_m3: Optional[float] = None,
    ) -> float:
        """
        Converts fuel flow rate from L/h to kg/s using temperature-dependent density:
        m_dot_fuel = (V_dot / 3,600,000) * rho_fuel(T)
        """
        rho = density_kg_m3 if density_kg_m3 is not None else self.params.get_fuel_density(fuel_temp_c)
        m_dot_kg_s = (max(0.0, fuel_flow_lph) / 3600000.0) * rho
        return float(m_dot_kg_s)

    def mass_flow_to_volumetric(
        self,
        fuel_mass_flow_kg_s: float,
        fuel_temp_c: float = 20.0,
        density_kg_m3: Optional[float] = None,
    ) -> float:
        """Converts fuel mass flow rate kg/s to volumetric rate L/h."""
        rho = density_kg_m3 if density_kg_m3 is not None else self.params.get_fuel_density(fuel_temp_c)
        if rho <= 0.0:
            return 0.0
        return float((max(0.0, fuel_mass_flow_kg_s) / rho) * 3600000.0)

    def calculate_expected_fuel_flow(
        self,
        throttle_pct: float,
        rpm: float,
        map_bar: float,
    ) -> float:
        """
        Estimates expected fuel flow in L/h based on FADEC fueling maps.
        Idle: ~2.8 L/h. Maximum takeoff: ~38.5 L/h (132 kW).
        """
        th_ratio = max(0.0, min(100.0, throttle_pct)) / 100.0
        rpm_ratio = max(0.2, min(1.15, rpm / 3880.0))

        # Base idle consumption plus power demand
        base_idle_lph = 2.80 * (1.0 - th_ratio) * (rpm / self.params.idle_rpm)
        # Full power scaling up to ~38.5 L/h
        power_fuel_lph = 38.50 * (th_ratio ** 1.25) * (rpm_ratio ** 0.5)

        total_lph = base_idle_lph + power_fuel_lph
        return float(np.clip(total_lph, 1.5, 45.0))

    def calculate_equivalence_ratio(
        self,
        m_dot_fuel_kg_s: float,
        m_dot_air_kg_s: float,
    ) -> Tuple[float, float]:
        """
        Calculates:
        1. Actual Air-Fuel Ratio: AFR = m_dot_air / m_dot_fuel
        2. Excess Air Ratio: lambda = AFR / AFR_stoich
        Returns: (lambda_ratio, equivalence_ratio_phi)
        """
        if m_dot_fuel_kg_s <= 1e-6 or m_dot_air_kg_s <= 1e-6:
            return (99.0, 0.01)

        afr = m_dot_air_kg_s / m_dot_fuel_kg_s
        lambda_val = afr / self.params.stoich_afr
        phi = 1.0 / max(0.1, lambda_val)
        return (float(lambda_val), float(phi))
