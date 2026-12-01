"""
PROJECT SPECTAR - Mission Risk Assessor
Determines overall qualitative mission risk category: LOW, MODERATE, HIGH, or INDETERMINATE,
with strict criteria for evidence adequacy.
"""

from typing import List, Dict, Set, Optional, Any
from enum import Enum
from dataclasses import dataclass

from .risk_contributors import MissionRiskContributor
from .fmea_engine import FMEAEngine, default_fmea_engine
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.health.health_state import EngineHealthAssessment, EngineHealthState
from mission_reliability.profiles.mission_profile import MissionProfile


class RiskCategory(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    INDETERMINATE = "INDETERMINATE"


@dataclass
class MissionRiskAssessment:
    category: RiskCategory
    color: str
    primary_concerns: List[str]
    risk_contributors: List[MissionRiskContributor]
    rationale: str
    assessment_limitations: List[str]

    @property
    def contributors(self) -> List[MissionRiskContributor]:
        return self.risk_contributors

    @property
    def composite_score(self) -> float:
        if self.category == RiskCategory.LOW:
            return 12.0
        elif self.category == RiskCategory.MODERATE:
            return 45.0
        elif self.category == RiskCategory.HIGH:
            return 82.0
        return 50.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "color": self.color,
            "composite_score": self.composite_score,
            "primary_concerns": self.primary_concerns,
            "risk_contributors": [rc.to_dict() for rc in self.risk_contributors],
            "rationale": self.rationale,
            "assessment_limitations": self.assessment_limitations,
        }


class MissionRiskAssessor:
    """Evaluates mission risk without inventing arbitrary failure probabilities."""

    def __init__(self, fmea_engine: Optional[FMEAEngine] = None):
        self.fmea_engine = fmea_engine or default_fmea_engine

    def assess_risk(
        self,
        active_hypotheses: List[FaultHypothesis],
        health_assessment: Optional[EngineHealthAssessment] = None,
        profile: Optional[MissionProfile] = None,
        degraded_sensors: Optional[Set[str]] = None,
        dataset_domain: str = "AERO_PISTON",
    ) -> MissionRiskAssessment:
        deg_sensors = degraded_sensors or set()
        concerns = []
        limitations = []
        contributors: List[MissionRiskContributor] = []

        domain_upper = dataset_domain.upper()

        # 1. Check for INDETERMINATE triggers
        # Rule A: Cross-domain dataset (e.g. automotive or marine) cannot generate certified aero risk
        if "AUTOMOTIVE" in domain_upper or "MARINE" in domain_upper or "ELECTRIC" in domain_upper:
            limitations.append(
                f"Data source is {dataset_domain}. Non-aero propulsion physics prevents valid flight risk evaluation."
            )
            return MissionRiskAssessment(
                category=RiskCategory.INDETERMINATE,
                color="#6B7280",
                primary_concerns=["Cross-domain data source invalid for aero-piston risk assessment."],
                risk_contributors=[],
                rationale="Risk is indeterminate because the observation domain is physically non-comparable to certified aviation engines.",
                assessment_limitations=limitations,
            )

        # Rule B: Sensor quality starvation (2+ critical sensors degraded)
        critical_sensor_set = {"engine_speed_rpm", "oil_pressure_bar", "coolant_temperature_c", "manifold_pressure_bar"}
        compromised_critical = critical_sensor_set.intersection(deg_sensors)
        if len(compromised_critical) >= 2:
            limitations.append(
                f"Multiple critical sensors degraded: {', '.join(compromised_critical)}. Insufficient observability."
            )
            return MissionRiskAssessment(
                category=RiskCategory.INDETERMINATE,
                color="#6B7280",
                primary_concerns=["Insufficient sensor observability for risk evaluation."],
                risk_contributors=[],
                rationale="Risk is indeterminate due to severe sensor data starvation.",
                assessment_limitations=limitations,
            )

        # Rule C: High epistemic uncertainty in health assessment
        if health_assessment and health_assessment.uncertainty_bounds.get("epistemic", 0.0) > 0.50:
            limitations.append("Epistemic uncertainty exceeds 0.50; mission risk cannot be reliably bounded.")
            return MissionRiskAssessment(
                category=RiskCategory.INDETERMINATE,
                color="#6B7280",
                primary_concerns=["High epistemic uncertainty in upstream health assessment."],
                risk_contributors=[],
                rationale="Risk is indeterminate because health evidence has high uncertainty.",
                assessment_limitations=limitations,
            )

        # 2. Extract Risk Contributors from Active Hypotheses
        has_emergency = False
        has_warning = False
        has_caution = False

        for hyp in active_hypotheses:
            if hyp.state == HypothesisState.DISMISSED:
                continue

            fmea_entry = self.fmea_engine.get_entry(hyp.fault_code)
            local_effect = fmea_entry.potential_local_effect if fmea_entry else "Local degradation."
            mission_effect = fmea_entry.potential_mission_effect if fmea_entry else "Potential operational constraint."

            dur = (hyp.last_updated_timestamp - hyp.first_detected_timestamp)
            if dur <= 0:
                dur = float(hyp.consecutive_frames_active)

            rc = MissionRiskContributor.create(
                title=f"{hyp.fault_name} ({hyp.state.value})",
                description=local_effect,
                related_subsystem=hyp.subsystem.value,
                evidence_source=f"Phase 9 Diagnostics ({hyp.confidence:.1%} conf)",
                persistence_seconds=dur,
                affected_segments=["ALL"] if hyp.severity.value in ("EMERGENCY", "CRITICAL") else ["CLIMB", "CRUISE"],
                potential_mission_relevance=mission_effect,
                uncertainty_level="LOW" if hyp.confidence >= 0.80 else "MEDIUM",
                assessment_limitations="Requires continuous monitoring.",
            )
            contributors.append(rc)
            concerns.append(f"{hyp.fault_name}: {mission_effect}")

            if hyp.severity.value in ("EMERGENCY", "CRITICAL"):
                has_emergency = True
            elif hyp.severity.value == "WARNING":
                has_warning = True
            elif hyp.severity.value == "CAUTION":
                has_caution = True

        # Check health assessment state
        if health_assessment and health_assessment.overall_state == EngineHealthState.CRITICAL:
            has_emergency = True
        elif health_assessment and health_assessment.overall_state == EngineHealthState.ANOMALOUS:
            has_warning = True

        # 3. Categorize Risk
        if has_emergency:
            cat = RiskCategory.HIGH
            color = "#EF4444"
            rationale = "High operational risk: Active emergency or critical fault hypothesis identified. Immediate abort or forced landing required."
        elif has_warning or (health_assessment and health_assessment.overall_state == EngineHealthState.DEGRADED):
            cat = RiskCategory.MODERATE
            color = "#F59E0B"
            rationale = "Moderate operational risk: Subsystem degradation or warning fault active. Operational constraints apply."
        elif has_caution or len(deg_sensors) > 0:
            cat = RiskCategory.MODERATE
            color = "#F59E0B"
            rationale = "Moderate operational risk: Caution fault or single sensor degradation present. Monitor trends closely."
        else:
            cat = RiskCategory.LOW
            color = "#10B981"
            rationale = "Low operational risk: All monitored engine subsystems operating within normal certified limits."

        return MissionRiskAssessment(
            category=cat,
            color=color,
            primary_concerns=concerns if concerns else ["No active high-risk conditions identified."],
            risk_contributors=contributors,
            rationale=rationale,
            assessment_limitations=limitations,
        )


default_risk_assessor = MissionRiskAssessor()
