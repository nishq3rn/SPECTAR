"""
PROJECT SPECTAR - Health Assessment Uncertainty Engine
Quantifies aleatoric (stochastic noise) and epistemic (lack of calibration / missing data)
uncertainties to establish rigorous confidence intervals on Engine Health Index.
"""

from typing import Dict, List, Set, Optional


class HealthUncertaintyEngine:
    """Calculates composite uncertainty bounds on diagnostic health estimations."""

    def __init__(self):
        self.critical_sensors: Set[str] = {
            "engine_speed_rpm",
            "manifold_pressure_bar",
            "oil_pressure_bar",
            "coolant_temperature_c",
            "fuel_flow_lph",
        }

    def compute_uncertainty(
        self,
        available_sensors: Set[str],
        degraded_sensors: Set[str],
        dataset_domain: str,
        is_transient: bool = False,
        sensor_noise_sigma: float = 0.02,
    ) -> Dict[str, float]:
        """
        Computes uncertainty parameters.
        Returns:
            {
                "aleatoric": float,
                "epistemic": float,
                "composite_uncertainty": float,
                "margin_ehi": float,
            }
        """
        # 1. Epistemic Uncertainty
        epistemic = 0.0

        # Penalty for missing critical sensors
        missing_critical = [s for s in self.critical_sensors if s not in available_sensors]
        epistemic += len(missing_critical) * 0.12

        # Penalty for degraded sensors
        epistemic += len(degraded_sensors) * 0.08

        # Penalty for cross-domain uncertified data
        domain_upper = dataset_domain.upper()
        if "AUTOMOTIVE" in domain_upper or "MARINE" in domain_upper or "ELECTRIC" in domain_upper:
            epistemic += 0.35
        elif "SYNTHETIC" in domain_upper:
            epistemic += 0.05

        # 2. Aleatoric Uncertainty
        aleatoric = sensor_noise_sigma
        if is_transient:
            aleatoric += 0.08  # Dynamic transient noise factor

        epistemic = min(0.60, epistemic)
        aleatoric = min(0.30, aleatoric)

        # Composite uncertainty score in [0.0, 1.0]
        composite = min(0.95, (epistemic * 0.70) + (aleatoric * 0.30))

        # Margin in EHI points (up to +/- 20 points for high uncertainty)
        margin_ehi = composite * 25.0

        return {
            "aleatoric": round(aleatoric, 4),
            "epistemic": round(epistemic, 4),
            "composite_uncertainty": round(composite, 4),
            "margin_ehi": round(margin_ehi, 2),
        }

    def compute_bounds(self, health_index: float, margin_ehi: float) -> Dict[str, float]:
        lower = max(0.0, health_index - margin_ehi)
        upper = min(100.0, health_index + margin_ehi)
        return {
            "lower_bound": round(lower, 2),
            "upper_bound": round(upper, 2),
            "margin": round(margin_ehi, 2),
        }


default_uncertainty_engine = HealthUncertaintyEngine()
