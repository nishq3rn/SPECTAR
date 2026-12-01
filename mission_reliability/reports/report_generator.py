"""
PROJECT SPECTAR - Mission Report Generator
Synthesizes the comprehensive 6-section Mission Reliability Report from
actual calculated backend assessments without hardcoded demonstration outputs.
"""

from typing import Dict, List, Optional, Any
import time
import uuid

from .mission_report import MissionReport
from mission_reliability.assessment.mission_assessor import MissionAssessmentResult
from mission_reliability.profiles.mission_profile import MissionProfile
from diagnostics.health.health_state import EngineHealthAssessment


class MissionReportGenerator:
    """Generates comprehensive mission assessments matching Document SPEC-DOC-155."""

    @staticmethod
    def generate_report(
        assessment: MissionAssessmentResult,
        profile: MissionProfile,
        health_assessment: Optional[EngineHealthAssessment] = None,
    ) -> MissionReport:
        report_id = f"REP_{profile.mission_id}_{uuid.uuid4().hex[:8].upper()}"
        timestamp_str = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())

        # Section A: Mission Information
        mission_info = {
            "mission_id": profile.mission_id,
            "mission_name": profile.name,
            "platform_id": profile.platform_id,
            "engine_config_id": profile.engine_config_id,
            "profile_version": profile.version,
            "total_planned_duration_hours": round(profile.total_planned_duration_s / 3600.0, 2),
            "total_planned_segments": len(profile.segments),
            "configured_fuel_capacity_liters": profile.fuel_capacity_l,
            "assessment_timestamp": assessment.timestamp,
        }

        # Section B: Engine Health Summary
        if health_assessment:
            engine_summary = {
                "health_index": round(health_assessment.health_index, 2),
                "overall_state": health_assessment.overall_state.value,
                "degradation_velocity_per_min": health_assessment.degradation_velocity_per_min,
                "uncertainty_margin_ehi": health_assessment.uncertainty_bounds.get("margin_ehi", 0.0),
                "active_hypotheses_count": len(health_assessment.active_hypotheses),
                "diagnostic_summary": health_assessment.diagnostic_summary,
            }
        else:
            engine_summary = {
                "health_index": None,
                "overall_state": "UNAVAILABLE",
                "diagnostic_summary": "Upstream engine health telemetry not connected.",
            }

        # Section C: Mission-Relevant Analysis
        mission_analysis = {
            "power_margin": assessment.power_margin_summary,
            "fuel_endurance": assessment.fuel_endurance_summary,
            "segment_breakdown": assessment.segment_assessments,
        }

        # Section D: Risk Contributors
        risk_contributors = [
            rc.to_dict() for rc in assessment.risk_assessment.risk_contributors
        ]

        # Section E: Reliability Analysis
        reliability_analysis = {
            "condition_based_model": assessment.condition_reliability_summary,
            "statistical_survival_status": "DATA_UNAVAILABLE_FOR_AERO_PISTON_SURVIVAL",
            "statistical_survival_note": (
                "Empirical failure-time dataset for Austro AE330 is unavailable in public aviation records. "
                "Condition-based health indicator used in lieu of unverified constant failure rate."
            ),
        }

        # Section F: Final Assessment
        final_assessment = {
            "mission_assessment_state": assessment.state.value,
            "state_rationale": assessment.state_rationale,
            "risk_category": assessment.risk_assessment.category.value,
            "risk_color": assessment.risk_assessment.color,
            "actionable_recommendations": assessment.actionable_recommendations,
            "identified_concerns": assessment.risk_assessment.primary_concerns,
            "unsupported_calculations": assessment.limitations,
            "certification_statement": (
                "SPECTAR is an advisory engineering monitoring system and does not constitute "
                "airworthiness certification or flight release authorization under EASA/FAA regulations."
            ),
        }

        return MissionReport(
            report_id=report_id,
            generated_at=timestamp_str,
            mission_info=mission_info,
            engine_health_summary=engine_summary,
            mission_relevant_analysis=mission_analysis,
            risk_contributors=risk_contributors,
            reliability_analysis=reliability_analysis,
            final_assessment=final_assessment,
        )


default_report_generator = MissionReportGenerator()
