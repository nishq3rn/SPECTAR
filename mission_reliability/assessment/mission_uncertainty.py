"""
PROJECT SPECTAR - Mission Assessment Uncertainty Engine
Quantifies mission-level epistemic uncertainty resulting from missing airframe specifications,
uncalibrated operational profiles, and degraded engine observability.
"""

from typing import Dict, List, Set, Optional, Any
from mission_reliability.profiles.mission_profile import MissionProfile
from diagnostics.health.health_state import EngineHealthAssessment


class MissionUncertaintyEngine:
    """Calculates overall uncertainty affecting mission feasibility and risk conclusions."""

    @staticmethod
    def evaluate_mission_uncertainty(
        profile: Optional[MissionProfile],
        health_assessment: Optional[EngineHealthAssessment],
        dataset_domain: str = "AERO_PISTON",
        degraded_sensors: Optional[Set[str]] = None,
    ) -> Dict[str, Any]:
        epistemic = 0.0
        contributing_factors = []

        # 1. Missing Airframe Specifications
        if not profile or profile.fuel_capacity_l is None:
            epistemic += 0.20
            contributing_factors.append("Aircraft fuel tank capacity not specified.")

        if not profile or profile.cruise_speed_kmh is None:
            epistemic += 0.10
            contributing_factors.append("Aircraft cruise airspeed not specified.")

        # 2. Cross-Domain Source Penalty
        domain_upper = dataset_domain.upper()
        if "AUTOMOTIVE" in domain_upper or "MARINE" in domain_upper or "ELECTRIC" in domain_upper:
            epistemic += 0.40
            contributing_factors.append(f"Observation dataset is {dataset_domain} (non-aero domain).")

        # 3. Sensor Quality Penalty
        deg = degraded_sensors or set()
        if deg:
            s_pen = len(deg) * 0.08
            epistemic += s_pen
            contributing_factors.append(f"Sensor degradation active on: {', '.join(deg)}.")

        # 4. Upstream Health Assessment Epistemic Uncertainty
        if health_assessment:
            up_ep = health_assessment.uncertainty_bounds.get("epistemic", 0.0)
            epistemic += up_ep * 0.35

        composite_uncertainty = min(1.0, max(0.05, epistemic))

        confidence_level = (
            "HIGH" if composite_uncertainty < 0.25
            else "MEDIUM" if composite_uncertainty < 0.50
            else "LOW"
        )

        return {
            "composite_mission_uncertainty": round(composite_uncertainty, 3),
            "composite_uncertainty_score": round(composite_uncertainty, 3),
            "assessment_confidence_level": confidence_level,
            "confidence_level": confidence_level,
            "contributing_uncertainty_factors": contributing_factors,
            "contributing_factors": contributing_factors,
            "is_high_uncertainty": composite_uncertainty >= 0.50,
        }


default_mission_uncertainty_engine = MissionUncertaintyEngine()
