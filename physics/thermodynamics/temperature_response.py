"""
PROJECT SPECTAR - Thermal Time Constants & Steady-State Convergence
Calculates asymptotic steady-state temperatures and thermal lag constants.
"""

from typing import Dict, Any, Optional
from physics.engine.engine_parameters import EngineParameters


class TemperatureResponseModel:
    """Evaluates thermal response dynamics and time constants."""

    def __init__(self, params: Optional[EngineParameters] = None):
        self.params = params or EngineParameters()

    def calculate_time_constants(self) -> Dict[str, float]:
        """
        Calculates characteristic thermal response times tau = C_th / Conductance:
        - Cylinder head: tau ~ 50 seconds
        - Coolant system: tau ~ 120 seconds
        - Oil sump: tau ~ 250 - 300 seconds
        """
        tau_head = self.params.head_capacitance_j_k / self.params.head_to_coolant_conductance_w_k
        tau_oil = self.params.oil_capacitance_j_k / self.params.oil_to_coolant_conductance_w_k
        # Coolant dissipation conductance
        g_coolant = self.params.radiator_heat_transfer_coeff * self.params.radiator_area_m2 * 20.0
        tau_coolant = self.params.coolant_capacitance_j_k / max(10.0, g_coolant)

        return {
            "tau_cylinder_head_s": round(tau_head, 1),
            "tau_engine_coolant_s": round(tau_coolant, 1),
            "tau_engine_oil_s": round(tau_oil, 1),
        }
