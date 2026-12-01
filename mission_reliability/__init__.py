"""
PROJECT SPECTAR - Mission Reliability & Operational Risk Analysis Package
========================================================================
Translates engine health evidence, physics observer residuals, and AI diagnostic
outputs into flight mission feasibility, power margins, fuel endurance, and risk assessments.
"""

from .profiles.mission_segment import MissionSegmentType, SegmentRequirements
from .profiles.mission_profile import MissionProfile
from .profiles.profile_validator import ProfileValidator, default_profile_validator

from .impact.health_impact_registry import (
    MissionImpactType,
    HealthImpactDefinition,
    HealthImpactRegistry,
    default_health_impact_registry,
)
from .impact.impact_mapper import (
    SegmentImpactResult,
    HealthImpactMapper,
    default_impact_mapper,
)

from .fuel.fuel_consumption import FuelConsumptionIntegrator, default_fuel_integrator
from .fuel.endurance_estimator import EnduranceEstimator, default_endurance_estimator

from .performance.power_margin import (
    PowerMarginResult,
    PowerMarginCalculator,
    default_power_margin_calculator,
)
from .performance.performance_estimator import (
    EnginePerformanceEstimator,
    default_performance_estimator,
)

from .risk.risk_contributors import MissionRiskContributor
from .risk.fmea_engine import FMEAEntry, FMEAEngine, default_fmea_engine
from .risk.risk_assessor import (
    RiskCategory,
    MissionRiskAssessment,
    MissionRiskAssessor,
    default_risk_assessor,
)

from .reliability.failure_data_validation import (
    FailureDataValidationResult,
    FailureDataValidator,
    default_failure_data_validator,
)
from .reliability.survival_analysis import (
    SurvivalAnalysisEngine,
    default_survival_engine,
)
from .reliability.reliability_model import (
    ConditionBasedReliabilityModel,
    default_condition_model,
)

from .scenarios.scenario_manager import (
    MissionScenario,
    ScenarioManager,
    default_scenario_manager,
)
from .scenarios.scenario_comparator import (
    ScenarioComparator,
    default_scenario_comparator,
)

from .assessment.mission_state import (
    MissionAssessmentState,
    MissionStateMachine,
    default_state_machine,
)
from .assessment.mission_uncertainty import (
    MissionUncertaintyEngine,
    default_mission_uncertainty_engine,
)
from .assessment.mission_assessor import (
    MissionAssessmentResult,
    MissionAssessor,
    default_mission_assessor,
)

from .reports.mission_report import MissionReport
from .reports.report_generator import (
    MissionReportGenerator,
    default_report_generator,
)

from .services.mission_service import (
    MissionService,
    default_mission_service,
)

__all__ = [
    "MissionSegmentType",
    "SegmentRequirements",
    "MissionProfile",
    "ProfileValidator",
    "default_profile_validator",
    "MissionImpactType",
    "HealthImpactDefinition",
    "HealthImpactRegistry",
    "default_health_impact_registry",
    "SegmentImpactResult",
    "HealthImpactMapper",
    "default_impact_mapper",
    "FuelConsumptionIntegrator",
    "default_fuel_integrator",
    "EnduranceEstimator",
    "default_endurance_estimator",
    "PowerMarginResult",
    "PowerMarginCalculator",
    "default_power_margin_calculator",
    "EnginePerformanceEstimator",
    "default_performance_estimator",
    "MissionRiskContributor",
    "FMEAEntry",
    "FMEAEngine",
    "default_fmea_engine",
    "RiskCategory",
    "MissionRiskAssessment",
    "MissionRiskAssessor",
    "default_risk_assessor",
    "FailureDataValidationResult",
    "FailureDataValidator",
    "default_failure_data_validator",
    "SurvivalAnalysisEngine",
    "default_survival_engine",
    "ConditionBasedReliabilityModel",
    "default_condition_model",
    "MissionScenario",
    "ScenarioManager",
    "default_scenario_manager",
    "ScenarioComparator",
    "default_scenario_comparator",
    "MissionAssessmentState",
    "MissionStateMachine",
    "default_state_machine",
    "MissionUncertaintyEngine",
    "default_mission_uncertainty_engine",
    "MissionAssessmentResult",
    "MissionAssessor",
    "default_mission_assessor",
    "MissionReport",
    "MissionReportGenerator",
    "default_report_generator",
    "MissionService",
    "default_mission_service",
]
