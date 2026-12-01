"""
PROJECT SPECTAR - Fuel Consumption Integration Engine
Calculates cumulative fuel consumed via trapezoidal numerical integration of
flow rates, handling volumetric (L/h) and mass (kg/s, kg/h) conversions.
"""

from typing import List, Tuple, Dict, Any, Optional
import numpy as np


class FuelConsumptionIntegrator:
    """Performs numerical integration of fuel flow time series."""

    def __init__(self, fuel_density_kg_m3: float = 840.0):
        # Jet A-1 standard density at 15 C: 840 kg/m^3 (0.840 kg/L)
        self.fuel_density_kg_m3 = fuel_density_kg_m3
        self.density_kg_per_l = fuel_density_kg_m3 / 1000.0

    def integrate_flow_series(
        self,
        timestamps_s: List[float],
        fuel_flow_lph: List[float],
    ) -> Dict[str, float]:
        """
        Integrates a series of (timestamp_s, fuel_flow_lph) observations.
        Returns:
            {
                "fuel_consumed_liters": float,
                "fuel_consumed_kg": float,
                "duration_seconds": float,
                "average_flow_lph": float,
            }
        """
        if len(timestamps_s) < 2 or len(fuel_flow_lph) < 2:
            return {
                "fuel_consumed_liters": 0.0,
                "fuel_consumed_kg": 0.0,
                "duration_seconds": 0.0,
                "average_flow_lph": fuel_flow_lph[0] if fuel_flow_lph else 0.0,
            }

        t_arr = np.array(timestamps_s, dtype=float)
        # Convert L/h to L/s for trapezoidal integration over seconds
        flow_lps = np.array(fuel_flow_lph, dtype=float) / 3600.0

        # Enforce non-negative flow
        flow_lps = np.clip(flow_lps, a_min=0.0, a_max=None)

        # Trapezoidal rule: integral of flow over time in seconds
        consumed_liters = float(np.trapezoid(flow_lps, t_arr))
        consumed_kg = consumed_liters * self.density_kg_per_l
        duration_s = float(t_arr[-1] - t_arr[0])
        avg_flow_lph = (consumed_liters / (duration_s / 3600.0)) if duration_s > 0 else 0.0

        return {
            "fuel_consumed_liters": round(consumed_liters, 4),
            "fuel_consumed_kg": round(consumed_kg, 4),
            "duration_seconds": round(duration_s, 2),
            "average_flow_lph": round(avg_flow_lph, 2),
        }

    def integrate_time_series(
        self,
        time_points_s: List[float],
        flow_rates_lph: List[float],
    ) -> Dict[str, float]:
        """Alias for integrate_flow_series."""
        return self.integrate_flow_series(timestamps_s=time_points_s, fuel_flow_lph=flow_rates_lph)

    def convert_lph_to_kg_s(self, flow_lph: float) -> float:
        """Converts liters per hour to kilograms per second."""
        return (flow_lph * self.density_kg_per_l) / 3600.0

    def convert_kg_s_to_lph(self, flow_kg_s: float) -> float:
        """Converts kilograms per second to liters per hour."""
        return (flow_kg_s * 3600.0) / self.density_kg_per_l


default_fuel_integrator = FuelConsumptionIntegrator()
