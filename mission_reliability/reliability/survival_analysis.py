"""
PROJECT SPECTAR - Statistical Survival Analysis Models
Implements Exponential and Weibull survival formulations for research and sensitivity analysis.
STRICT AUDIT MANDATE: Clearly labeled as DEMONSTRATION ONLY unless certified empirical failure
datasets are supplied.
"""

from typing import Dict, List, Optional, Any
import math


class SurvivalAnalysisEngine:
    """Calculates statistical survival metrics with explicit qualification of demonstration status."""

    @staticmethod
    def calculate_exponential_reliability(
        duration_hours: float,
        assumed_failure_rate_per_hour: float = 1e-4,  # e.g. 1 failure per 10,000 flight hours
    ) -> Dict[str, Any]:
        """
        Calculates R(t) = exp(-lambda * t).
        STRICTLY LABELED AS DEMONSTRATION ESTIMATE.
        """
        if duration_hours < 0:
            return {"status": "INVALID_DURATION", "reliability": 0.0}

        r_t = math.exp(-assumed_failure_rate_per_hour * duration_hours)

        return {
            "model_type": "EXPONENTIAL",
            "status": "DEMONSTRATION_ONLY",
            "duration_hours": round(duration_hours, 2),
            "assumed_lambda_per_hour": assumed_failure_rate_per_hour,
            "calculated_reliability": round(r_t, 5),
            "assumptions": [
                "Constant hazard rate over time (memoryless).",
                "Zero mechanical wearout or thermal cycling aging.",
                "Parameters are theoretical demonstration values, NOT derived from Austrian AE330 empirical tear-downs.",
            ],
            "certification_caveat": (
                "DO NOT USE FOR FLIGHT AUTHORIZATION. This calculation illustrates sensitivity to mission duration "
                "under an unverified exponential assumption."
            ),
        }

    @staticmethod
    def calculate_weibull_reliability(
        operating_hours: float,
        mission_duration_hours: float,
        shape_parameter_beta: float = 2.1,  # Wearout regime
        scale_parameter_eta_hours: float = 1800.0,  # 1800 hour TBO proxy
    ) -> Dict[str, Any]:
        """
        Calculates conditional Weibull survival:
        R(t_mission | t_operated) = R(t_operated + t_mission) / R(t_operated)
        STRICTLY LABELED AS RESEARCH/DEMONSTRATION ESTIMATE.
        """
        t0 = max(0.0, operating_hours)
        t1 = t0 + max(0.0, mission_duration_hours)

        r_t0 = math.exp(-math.pow(t0 / scale_parameter_eta_hours, shape_parameter_beta))
        r_t1 = math.exp(-math.pow(t1 / scale_parameter_eta_hours, shape_parameter_beta))

        conditional_r = (r_t1 / r_t0) if r_t0 > 1e-9 else 0.0

        return {
            "model_type": "WEIBULL_CONDITIONAL",
            "status": "DEMONSTRATION_ONLY",
            "prior_operating_hours": t0,
            "mission_duration_hours": mission_duration_hours,
            "shape_beta": shape_parameter_beta,
            "scale_eta_hours": scale_parameter_eta_hours,
            "conditional_reliability": round(conditional_r, 5),
            "assumptions": [
                f"Progressive wearout active with beta={shape_parameter_beta}.",
                f"Characteristic life eta={scale_parameter_eta_hours} hours corresponds to engine overhaul TBO.",
            ],
            "certification_caveat": (
                "DO NOT USE FOR FLIGHT CLEARANCE. Demonstrates age-dependent wearout modeling on research data."
            ),
        }


default_survival_engine = SurvivalAnalysisEngine()
