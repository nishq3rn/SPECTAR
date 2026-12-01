"""
Tests for Explainable Diagnostic Explanations and Evidence Attribution Summaries.
"""

import pytest
from diagnostics.explanations.diagnostic_explainer import DiagnosticExplainer
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType
from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
)


def test_hypothesis_explanation():
    explainer = DiagnosticExplainer()

    prov = EvidenceProvenance(
        source_identifier="PHYSICS_OBSERVER_COOLANT",
        timestamp=100.0,
        feature_names=["coolant_temperature_c"],
    )
    sup_item = DiagnosticEvidenceItem.create(
        target_fault="FAULT_RAD_FOULING",
        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
        polarity=EvidencePolarity.SUPPORTING,
        confidence=0.92,
        weight=0.50,
        description="Coolant temp residual +9.2 C above expected model baseline.",
        provenance=prov,
    )

    hyp = FaultHypothesis.create(
        fault_code="FAULT_RAD_FOULING",
        fault_name="Radiator Heat Exchanger Fouling",
        subsystem=SubsystemType.COOLING,
        severity=FaultSeverity.WARNING,
        initial_confidence=0.88,
        timestamp=100.0,
        evidence=[sup_item],
        recommended_action="Increase airspeed to enhance ram-air cooling.",
    )
    hyp.state = HypothesisState.CONFIRMED_BY_EVIDENCE

    explanation = explainer.explain_hypothesis(hyp)
    assert explanation["hypothesis_id"] == hyp.hypothesis_id
    assert explanation["fault_code"] == "FAULT_RAD_FOULING"
    assert explanation["state"] == "CONFIRMED_BY_EVIDENCE"
    assert "Radiator Heat Exchanger Fouling" in explanation["explanation_narrative"]
    assert "Increase airspeed" in explanation["recommended_action"]
    assert explanation["evidence_breakdown"]["supporting_count"] == 1
