"""
PROJECT SPECTAR - Fuel Endurance Estimator
Evaluates fuel burn against mission segment budgets, remaining fuel volume,
and estimated flight endurance with transparent assumptions.
"""

from typing import Dict, List, Optional, Any
from .fuel_consumption import FuelConsumptionIntegrator, default_fuel_integrator
from mission_reliability.profiles.mission_profile import MissionProfile


class EnduranceEstimator:
    """Estimates endurance and validates fuel consumption against mission profiles."""

    def __init__(self, integrator: Optional[FuelConsumptionIntegrator] = None):
        self.integrator = integrator or default_fuel_integrator

    def evaluate_endurance(
        self,
        current_fuel_flow_lph: float,
        total_consumed_liters: float,
        initial_fuel_capacity_l: Optional[float] = None,
        reserve_fuel_l: float = 20.0,
    ) -> Dict[str, Any]:
        """
        Estimates remaining endurance.
        If initial_fuel_capacity_l is None, explicitly reports that remaining fuel is unavailable!
        """
        if current_fuel_flow_lph <= 0.1:
            # Engine stopped or zero flow
            rate_lph = 0.1
        else:
            rate_lph = current_fuel_flow_lph

        if initial_fuel_capacity_l is None:
            return {
                "fuel_capacity_status": "UNAVAILABLE",
                "total_consumed_liters": round(total_consumed_liters, 2),
                "current_burn_rate_lph": round(rate_lph, 2),
                "remaining_fuel_liters": None,
                "remaining_endurance_hours": None,
                "remaining_endurance_minutes": None,
                "assumptions_and_limitations": (
                    "Aircraft fuel tank capacity is not configured. Remaining endurance "
                    "cannot be calculated without initial fuel volume."
                ),
            }

        remaining_usable_l = max(0.0, initial_fuel_capacity_l - total_consumed_liters)
        remaining_after_reserve_l = max(0.0, remaining_usable_l - reserve_fuel_l)

        endurance_hours = (remaining_after_reserve_l / rate_lph) if rate_lph > 0.0 else 0.0
        endurance_minutes = endurance_hours * 60.0

        return {
            "fuel_capacity_status": "CONFIGURED",
            "initial_capacity_liters": initial_fuel_capacity_l,
            "total_consumed_liters": round(total_consumed_liters, 2),
            "remaining_fuel_liters": round(remaining_usable_l, 2),
            "reserve_fuel_liters": reserve_fuel_l,
            "current_burn_rate_lph": round(rate_lph, 2),
            "remaining_endurance_hours": round(endurance_hours, 2),
            "remaining_endurance_minutes": round(endurance_minutes, 1),
            "assumptions_and_limitations": (
                f"Endurance assumes constant burn rate of {rate_lph:.1f} L/h and a "
                f"{reserve_fuel_l:.1f} L reserve margin. True endurance will vary with mission power settings."
            ),
        }

    def estimate_endurance(
        self,
        current_fuel_quantity_l: float,
        current_fuel_flow_lph: float,
        fuel_capacity_l: Optional[float] = None,
        reserve_allowance_l: float = 15.0,
    ) -> Any:
        """Helper that accepts fuel quantity and flow and returns an endurance estimate."""
        consumed = max(0.0, (fuel_capacity_l - current_fuel_quantity_l)) if fuel_capacity_l else 0.0
        res_dict = self.evaluate_endurance(
            current_fuel_flow_lph=current_fuel_flow_lph,
            total_consumed_liters=consumed,
            initial_fuel_capacity_l=fuel_capacity_l or current_fuel_quantity_l,
            reserve_fuel_l=reserve_allowance_l,
        )
        
        class EnduranceResult:
            def __init__(self, data):
                self._data = data
            def to_dict(self):
                return self._data

        return EnduranceResult(res_dict)

    def compare_against_profile_budget(
        self,
        profile: MissionProfile,
        actual_consumed_liters: float,
        elapsed_time_s: float,
    ) -> Dict[str, Any]:
        """Compares actual fuel burn against the planned profile fuel burn budget."""
        planned_total_l = profile.total_planned_fuel_l
        total_time_s = profile.total_planned_duration_s

        fraction_time = min(1.0, elapsed_time_s / total_time_s) if total_time_s > 0 else 0.0
        expected_burn_at_t = planned_total_l * fraction_time

        delta_l = actual_consumed_liters - expected_burn_at_t
        pct_diff = (delta_l / expected_burn_at_t * 100.0) if expected_burn_at_t > 0 else 0.0

        is_excessive = delta_l > 5.0 and pct_diff > 15.0

        return {
            "mission_id": profile.mission_id,
            "planned_total_fuel_liters": round(planned_total_l, 2),
            "expected_burn_at_elapsed_liters": round(expected_burn_at_t, 2),
            "actual_consumed_liters": round(actual_consumed_liters, 2),
            "fuel_burn_discrepancy_liters": round(delta_l, 2),
            "percentage_difference": round(pct_diff, 1),
            "is_excessive_consumption": is_excessive,
            "note": (
                "Excessive fuel consumption detected relative to planned mission profile."
                if is_excessive
                else "Fuel consumption within normal profile tolerance."
            ),
        }


default_endurance_estimator = EnduranceEstimator()
