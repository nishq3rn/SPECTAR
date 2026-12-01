"""
PROJECT SPECTAR - Mission Reliability & Risk Assessor
Master assessment orchestrator synthesizing mission segments, engine health evidence,
power margins, fuel endurance, and risk contributors into an auditable mission assessment.
"""

from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass, field
import time
import uuid

from mission_reliability.profiles.mission_profile import MissionProfile
from mission_reliability.profiles.mission_segment import SegmentRequirements
from mission_reliability.profiles.profile_validator import ProfileValidator, default_profile_validator
from mission_reliability.impact.impact_mapper import HealthImpactMapper, default_impact_mapper, SegmentImpactResult
from mission_reliability.fuel.fuel_consumption import FuelConsumptionIntegrator, default_fuel_integrator
from mission_reliability.fuel.endurance_estimator import EnduranceEstimator, default_endurance_estimator
from mission_reliability.performance.power_margin import PowerMarginCalculator, default_power_margin_calculator, PowerMarginResult
from mission_reliability.performance.performance_estimator import EnginePerformanceEstimator, default_performance_estimator
from mission_reliability.risk.risk_assessor import MissionRiskAssessor, default_risk_assessor, MissionRiskAssessment, RiskCategory
from mission_reliability.reliability.reliability_model import ConditionBasedReliabilityModel, default_condition_model
from .mission_state import MissionAssessmentState, MissionStateMachine, default_state_machine
from .mission_uncertainty import MissionUncertaintyEngine, default_mission_uncertainty_engine

from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis
from diagnostics.health.health_state import EngineHealthAssessment
from physics.engine.engine_state import EngineOutputs


@dataclass
class MissionAssessmentResult:
    assessment_id: str
    mission_id: str
    engine_id: str
    timestamp: float
    state: MissionAssessmentState
    state_rationale: str
    risk_assessment: MissionRiskAssessment
    segment_assessments: List[Dict[str, Any]]
    power_margin_summary: Dict[str, Any]
    fuel_endurance_summary: Dict[str, Any]
    condition_reliability_summary: Dict[str, Any]
    uncertainty_summary: Dict[str, Any]
    actionable_recommendations: List[str]
    limitations: List[str]
    created_at: float = field(default_factory=time.time)

    @property
    def operational_constraints(self) -> List[str]:
        constraints = []
        for s in self.segment_assessments:
            constraints.extend(s.get("operational_constraints", []))
        return list(dict.fromkeys(constraints)) if constraints else self.actionable_recommendations

    def to_dict(self) -> Dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "mission_id": self.mission_id,
            "engine_id": self.engine_id,
            "timestamp": self.timestamp,
            "state": self.state.value,
            "state_rationale": self.state_rationale,
            "risk_assessment": self.risk_assessment.to_dict(),
            "segment_assessments": self.segment_assessments,
            "power_margin_summary": self.power_margin_summary,
            "fuel_endurance_summary": self.fuel_endurance_summary,
            "condition_reliability_summary": self.condition_reliability_summary,
            "uncertainty_summary": self.uncertainty_summary,
            "actionable_recommendations": self.actionable_recommendations,
            "limitations": self.limitations,
            "created_at": self.created_at,
        }


class MissionAssessor:
    """Master evaluator translating engine condition into flight mission feasibility and risk."""

    def __init__(
        self,
        validator: Optional[ProfileValidator] = None,
        impact_mapper: Optional[HealthImpactMapper] = None,
        fuel_integrator: Optional[FuelConsumptionIntegrator] = None,
        endurance_estimator: Optional[EnduranceEstimator] = None,
        power_calc: Optional[PowerMarginCalculator] = None,
        perf_estimator: Optional[EnginePerformanceEstimator] = None,
        risk_assessor: Optional[MissionRiskAssessor] = None,
        condition_model: Optional[ConditionBasedReliabilityModel] = None,
        state_machine: Optional[MissionStateMachine] = None,
        uncertainty_engine: Optional[MissionUncertaintyEngine] = None,
    ):
        self.validator = validator or default_profile_validator
        self.impact_mapper = impact_mapper or default_impact_mapper
        self.fuel_integrator = fuel_integrator or default_fuel_integrator
        self.endurance_estimator = endurance_estimator or default_endurance_estimator
        self.power_calc = power_calc or default_power_margin_calculator
        self.perf_estimator = perf_estimator or default_performance_estimator
        self.risk_assessor = risk_assessor or default_risk_assessor
        self.condition_model = condition_model or default_condition_model
        self.state_machine = state_machine or default_state_machine
        self.uncertainty_engine = uncertainty_engine or default_mission_uncertainty_engine

    def assess_mission(
        self,
        profile: MissionProfile,
        engine_id: str = "AE330_TEST_01",
        timestamp: float = 0.0,
        health_assessment: Optional[EngineHealthAssessment] = None,
        active_hypotheses: Optional[List[FaultHypothesis]] = None,
        twin_outputs: Optional[EngineOutputs] = None,
        current_fuel_flow_lph: float = 0.0,
        total_fuel_consumed_l: float = 0.0,
        degraded_sensors: Optional[Set[str]] = None,
        dataset_domain: str = "AERO_PISTON",
    ) -> MissionAssessmentResult:
        hyps = active_hypotheses or []
        deg_s = degraded_sensors or set()
        recommendations = []
        limitations = []

        # 1. Profile Validation
        is_prof_valid, prof_errors = self.validator.validate(profile)
        if not is_prof_valid:
            limitations.extend(prof_errors)

        # 2. Risk Assessment
        risk_result = self.risk_assessor.assess_risk(
            active_hypotheses=hyps,
            health_assessment=health_assessment,
            profile=profile,
            degraded_sensors=deg_s,
            dataset_domain=dataset_domain,
        )
        limitations.extend(risk_result.assessment_limitations)

        # 3. Segment Assessments & Power Margins
        segment_results = []
        min_margin_kw = 999.0
        min_margin_seg = "None"

        for seg in profile.segments:
            seg_impact = self.impact_mapper.evaluate_segment_impacts(
                segment=seg,
                active_hypotheses=hyps,
                health_assessment=health_assessment,
            )

            # Available power estimation for segment altitude and temperature
            is_takeoff = seg.segment_type.value == "TAKEOFF"
            avail_p_res = self.perf_estimator.estimate_available_power(
                altitude_m=seg.target_altitude_m,
                ambient_temp_c=seg.ambient_temperature_c,
                is_takeoff=is_takeoff,
                active_hypotheses=hyps,
                twin_outputs=twin_outputs,
            )
            avail_p_kw = avail_p_res["estimated_available_power_kw"]

            margin_res = self.power_calc.calculate_margin(
                available_power_kw=avail_p_kw,
                required_power_kw=seg.expected_power_kw,
                power_source="DERATED_PERFORMANCE_MODEL",
            )

            if margin_res.absolute_margin_kw < min_margin_kw and seg.expected_power_kw > 0:
                min_margin_kw = margin_res.absolute_margin_kw
                min_margin_seg = seg.name

            seg_entry = {
                "segment_id": seg.segment_id,
                "name": seg.name,
                "type": seg.segment_type.value,
                "duration_s": seg.expected_duration_s,
                "required_power_kw": seg.expected_power_kw,
                "estimated_available_power_kw": avail_p_kw,
                "power_margin_kw": margin_res.absolute_margin_kw,
                "power_margin_percent": margin_res.relative_margin_percent,
                "power_sufficient": margin_res.is_sufficient,
                "is_constrained": seg_impact.is_constrained,
                "operational_constraints": seg_impact.recommended_constraints,
                "engineering_explanations": seg_impact.engineering_explanations,
            }
            segment_results.append(seg_entry)

        # 4. Fuel & Endurance Analysis
        endurance_res = self.endurance_estimator.evaluate_endurance(
            current_fuel_flow_lph=current_fuel_flow_lph,
            total_consumed_liters=total_fuel_consumed_l,
            initial_fuel_capacity_l=profile.fuel_capacity_l,
        )

        fuel_budget_comp = self.endurance_estimator.compare_against_profile_budget(
            profile=profile,
            actual_consumed_liters=total_fuel_consumed_l,
            elapsed_time_s=timestamp,
        )

        if profile.fuel_capacity_l is None:
            limitations.append("Fuel capacity not configured. Remaining flight endurance is unavailable.")

        # 5. Condition-Based Reliability Projection
        remaining_duration_s = max(0.0, profile.total_planned_duration_s - timestamp)
        if health_assessment:
            cond_rel = self.condition_model.evaluate_condition_margin(
                health_assessment=health_assessment,
                remaining_duration_s=remaining_duration_s,
            )
        else:
            cond_rel = {
                "model_type": "CONDITION_BASED_HEALTH_PROJECTION",
                "status": "UNAVAILABLE",
                "current_health_index": None,
                "is_mission_sustainable": False,
                "assessment_summary": "Upstream health assessment unavailable.",
            }

        # 6. Mission Uncertainty
        unc_res = self.uncertainty_engine.evaluate_mission_uncertainty(
            profile=profile,
            health_assessment=health_assessment,
            dataset_domain=dataset_domain,
            degraded_sensors=deg_s,
        )

        # 7. State Machine Evaluation
        is_indeterminate = risk_result.category == RiskCategory.INDETERMINATE or unc_res["is_high_uncertainty"]
        has_elevated_concern = (
            risk_result.category == RiskCategory.HIGH or
            (cond_rel.get("is_mission_sustainable") is False and health_assessment is not None)
        )
        has_limitations = len(limitations) > 0 or risk_result.category == RiskCategory.MODERATE

        m_state, state_rat = self.state_machine.determine_state(
            has_profile=True,
            is_profile_valid=is_prof_valid,
            has_health_assessment=health_assessment is not None,
            is_indeterminate=is_indeterminate,
            has_elevated_concern=has_elevated_concern,
            has_limitations=has_limitations,
        )

        # 8. Actionable Recommendations
        if has_elevated_concern:
            recommendations.append("ELEVATED CONCERN: Execute contingency landing or immediate return-to-base.")
            for c in risk_result.primary_concerns:
                recommendations.append(f"Action: {c}")
        elif risk_result.category == RiskCategory.MODERATE:
            recommendations.append("OPERATIONAL RESTRICTION: Observe flight constraints on high-load segments.")
        else:
            recommendations.append("Normal mission continuation. Continue periodic telemetry sweeps.")

        aid = f"MA_{profile.mission_id}_{uuid.uuid4().hex[:8].upper()}"

        return MissionAssessmentResult(
            assessment_id=aid,
            mission_id=profile.mission_id,
            engine_id=engine_id,
            timestamp=timestamp,
            state=m_state,
            state_rationale=state_rat,
            risk_assessment=risk_result,
            segment_assessments=segment_results,
            power_margin_summary={
                "minimum_margin_kw": round(min_margin_kw, 2) if min_margin_kw != 999.0 else None,
                "most_constrained_segment": min_margin_seg,
            },
            fuel_endurance_summary={
                "endurance_metrics": endurance_res,
                "profile_budget_comparison": fuel_budget_comp,
            },
            condition_reliability_summary=cond_rel,
            uncertainty_summary=unc_res,
            actionable_recommendations=recommendations,
            limitations=limitations,
        )


default_mission_assessor = MissionAssessor()
