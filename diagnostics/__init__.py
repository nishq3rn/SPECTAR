"""
PROJECT SPECTAR - Intelligent Fault Diagnosis & Engine Health Assessment Package
================================================================================
Unified evidence-driven diagnosis, multi-source fusion, temporal validation,
and health index calculation for aero-piston engines.
"""

from diagnostics.taxonomy.fault_registry import (
    FaultSeverity,
    SubsystemType,
    FaultDefinition,
    FaultRegistry,
    default_fault_registry,
)
from diagnostics.taxonomy.diagnostic_capabilities import (
    CapabilityAssessment,
    DiagnosticCapabilityManager,
    default_capability_manager,
)
from diagnostics.evidence.evidence_schema import (
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
    DiagnosticEvidenceItem,
)
from diagnostics.evidence.evidence_collector import (
    EvidenceCollector,
    default_evidence_collector,
)
from diagnostics.evidence.evidence_validator import (
    EvidenceValidator,
    default_evidence_validator,
)
from diagnostics.fusion.fusion_engine import (
    FusionResult,
    DecisionFusionEngine,
    default_fusion_engine,
)
from diagnostics.hypotheses.fault_hypothesis import (
    HypothesisState,
    FaultHypothesis,
)
from diagnostics.hypotheses.hypothesis_manager import (
    HypothesisManager,
    default_hypothesis_manager,
)
from diagnostics.health.health_state import (
    EngineHealthState,
    SubsystemHealthScore,
    EngineHealthAssessment,
)
from diagnostics.health.health_index import (
    HealthIndexCalculator,
    default_health_index_calculator,
)
from diagnostics.health.health_uncertainty import (
    HealthUncertaintyEngine,
    default_uncertainty_engine,
)
from diagnostics.health.health_assessor import (
    EngineHealthAssessor,
    default_health_assessor,
)
from diagnostics.explanations.diagnostic_explainer import (
    DiagnosticExplainer,
    default_diagnostic_explainer,
)
from diagnostics.alerts.alert_manager import (
    AlertManager,
    default_alert_manager,
)
from diagnostics.services.diagnostic_service import (
    DiagnosticService,
    default_diagnostic_service,
)
from diagnostics.services.health_service import (
    HealthService,
    default_health_service,
)

__all__ = [
    "FaultSeverity",
    "SubsystemType",
    "FaultDefinition",
    "FaultRegistry",
    "default_fault_registry",
    "CapabilityAssessment",
    "DiagnosticCapabilityManager",
    "default_capability_manager",
    "EvidenceSourceType",
    "EvidencePolarity",
    "EvidenceProvenance",
    "DiagnosticEvidenceItem",
    "EvidenceCollector",
    "default_evidence_collector",
    "EvidenceValidator",
    "default_evidence_validator",
    "FusionResult",
    "DecisionFusionEngine",
    "default_fusion_engine",
    "HypothesisState",
    "FaultHypothesis",
    "HypothesisManager",
    "default_hypothesis_manager",
    "EngineHealthState",
    "SubsystemHealthScore",
    "EngineHealthAssessment",
    "HealthIndexCalculator",
    "default_health_index_calculator",
    "HealthUncertaintyEngine",
    "default_uncertainty_engine",
    "EngineHealthAssessor",
    "default_health_assessor",
    "DiagnosticExplainer",
    "default_diagnostic_explainer",
    "AlertManager",
    "default_alert_manager",
    "DiagnosticService",
    "default_diagnostic_service",
    "HealthService",
    "default_health_service",
]
