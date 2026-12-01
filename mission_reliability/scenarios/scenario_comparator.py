"""
PROJECT SPECTAR - Mission Scenario Comparator
Performs rigorous side-by-side comparison of multiple mission scenarios.
"""

from typing import Dict, List, Optional, Any
from .scenario_manager import MissionScenario, ScenarioManager, default_scenario_manager
from mission_reliability.risk.risk_assessor import MissionRiskAssessor, default_risk_assessor, RiskCategory
from mission_reliability.profiles.mission_profile import MissionProfile
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import default_fault_registry, SubsystemType, FaultSeverity


class ScenarioComparator:
    """Evaluates and compares different mission scenarios side-by-side."""

    def __init__(
        self,
        scenario_manager: Optional[ScenarioManager] = None,
        risk_assessor: Optional[MissionRiskAssessor] = None,
    ):
        self.scenario_manager = scenario_manager or default_scenario_manager
        self.risk_assessor = risk_assessor or default_risk_assessor

    def compare_scenarios(
        self,
        scenario_ids: Optional[List[str]] = None,
        profile: Optional[MissionProfile] = None,
        scenarios: Optional[List[MissionScenario]] = None,
    ) -> Dict[str, Any]:
        """
        Runs comparative risk and feasibility evaluations for specified scenario IDs or objects.
        """
        comparisons = []
        target_scenarios: List[MissionScenario] = []

        if scenarios is not None:
            target_scenarios = scenarios
        elif scenario_ids is not None:
            for sid in scenario_ids:
                scen = self.scenario_manager.get_scenario(sid)
                if scen:
                    target_scenarios.append(scen)

        for scen in target_scenarios:

            # Construct scenario fault hypotheses from injected failure taxonomy
            active_hyps = []
            for f_code in scen.injected_fault_codes:
                f_def = default_fault_registry.get(f_code)
                hyp = FaultHypothesis.create(
                    fault_code=f_code,
                    fault_name=f_def.name if f_def else f_code,
                    subsystem=f_def.subsystem if f_def else SubsystemType.MECHANICAL,
                    severity=f_def.severity if f_def else FaultSeverity.WARNING,
                    initial_confidence=0.88,
                    timestamp=100.0,
                    recommended_action=f_def.recommended_action if f_def else "Investigate",
                )
                hyp.state = HypothesisState.CONFIRMED_BY_EVIDENCE
                active_hyps.append(hyp)

            # Evaluate risk
            risk_eval = self.risk_assessor.assess_risk(
                active_hypotheses=active_hyps,
                degraded_sensors=set(scen.degraded_sensor_channels),
                dataset_domain="AERO_PISTON",
            )

            # Feasibility summary
            is_feasible = (risk_eval.category in (RiskCategory.LOW, RiskCategory.MODERATE)) and (scen.initial_ehi >= 55.0)

            comp_entry = {
                "scenario_id": scen.scenario_id,
                "name": scen.name,
                "is_synthetic": scen.is_synthetic,
                "initial_ehi": scen.initial_ehi,
                "risk_category": risk_eval.category.value,
                "risk_color": risk_eval.color,
                "is_mission_feasible": is_feasible,
                "active_fault_count": len(scen.injected_fault_codes),
                "degraded_sensor_count": len(scen.degraded_sensor_channels),
                "primary_concerns": risk_eval.primary_concerns,
                "operational_rationale": risk_eval.rationale,
                "limitations": risk_eval.assessment_limitations,
            }
            comparisons.append(comp_entry)

        return {
            "scenarios_evaluated_count": len(comparisons),
            "comparisons": comparisons,
        }


default_scenario_comparator = ScenarioComparator()
