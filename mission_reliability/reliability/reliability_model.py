"""
PROJECT SPECTAR - Condition-Based Reliability Model
Evaluates real-time mission completion capability based on observed Engine Health Index,
degradation velocity, and remaining mission duration.
"""

from typing import Dict, Any, Optional
from diagnostics.health.health_state import EngineHealthAssessment, EngineHealthState


class ConditionBasedReliabilityModel:
    """Calculates condition-based health margin projection over remaining mission duration."""

    def __init__(self, critical_ehi_cutoff: float = 40.0):
        self.critical_ehi_cutoff = critical_ehi_cutoff

    def evaluate_condition_margin(
        self,
        health_assessment: EngineHealthAssessment,
        remaining_duration_s: float,
    ) -> Dict[str, Any]:
        """
        Projects health state across remaining mission duration:
        EHI_projected = EHI_current + (velocity_per_min * remaining_minutes)
        """
        current_ehi = health_assessment.health_index
        rem_min = max(0.0, remaining_duration_s / 60.0)
        velocity_per_min = health_assessment.degradation_velocity_per_min

        # If velocity is slightly positive (e.g. noise recovery), cap at zero for conservative safety
        effective_vel = min(0.0, velocity_per_min)

        projected_drop = effective_vel * rem_min
        projected_ehi = max(0.0, current_ehi + projected_drop)

        # Margin to critical threshold (EHI = 40.0)
        current_margin = current_ehi - self.critical_ehi_cutoff
        projected_margin = projected_ehi - self.critical_ehi_cutoff

        is_sustainable = projected_ehi >= self.critical_ehi_cutoff

        # Normalized condition indicator [0.0, 1.0]
        if current_ehi <= self.critical_ehi_cutoff:
            cond_indicator = 0.0
        else:
            cond_indicator = min(1.0, current_margin / (100.0 - self.critical_ehi_cutoff))

        return {
            "model_type": "CONDITION_BASED_HEALTH_PROJECTION",
            "status": "SPECTAR_VERIFIED",
            "current_health_index": round(current_ehi, 2),
            "remaining_mission_duration_min": round(rem_min, 1),
            "degradation_velocity_per_min": round(velocity_per_min, 3),
            "projected_health_index_at_completion": round(projected_ehi, 2),
            "projected_margin_above_critical": round(projected_margin, 2),
            "is_mission_sustainable": is_sustainable,
            "condition_indicator_score": round(cond_indicator, 3),
            "assessment_summary": (
                f"Health projected to remain at {projected_ehi:.1f} EHI (margin: {projected_margin:+.1f} pts) at mission end."
                if is_sustainable
                else f"CRITICAL: Health projected to breach safety threshold ({projected_ehi:.1f} EHI) before mission completion!"
            ),
        }


default_condition_model = ConditionBasedReliabilityModel()
