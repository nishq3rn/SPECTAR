"""
Tests for Evidence Validation, Domain Firewalls, and Confidence Floors.
"""

import pytest
from diagnostics.evidence.evidence_validator import EvidenceValidator
from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
)


def test_cross_domain_discounting():
    validator = EvidenceValidator()
    prov = EvidenceProvenance(
        source_identifier="AUTO_MODEL_01",
        timestamp=10.0,
        feature_names=["engine_speed_rpm"],
        dataset_domain="AUTOMOTIVE_ENGINE",
    )
    item = DiagnosticEvidenceItem.create(
        target_fault="FAULT_INJECTOR_COKING",
        source_type=EvidenceSourceType.AI_FAULT_CLASSIFIER,
        polarity=EvidencePolarity.SUPPORTING,
        confidence=0.80,
        weight=0.30,
        description="Automotive benchmark classifier",
        provenance=prov,
    )

    valid, quarantined = validator.validate_evidence(
        evidence_items=[item],
        quality_reports={},
        operational_domain="AUTOMOTIVE_ENGINE",
    )

    assert len(valid) == 1
    # Check that confidence was discounted due to domain firewall
    assert valid[0].confidence < 0.50
    assert "CROSS-DOMAIN DISCOUNT" in valid[0].description


def test_confidence_floor_quarantine():
    validator = EvidenceValidator()
    prov = EvidenceProvenance(
        source_identifier="WEAK_DETECTOR",
        timestamp=10.0,
        feature_names=["engine_speed_rpm"],
    )
    # Evidence with confidence below noise floor (< 0.05)
    item = DiagnosticEvidenceItem.create(
        target_fault="FAULT_RAD_FOULING",
        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
        polarity=EvidencePolarity.SUPPORTING,
        confidence=0.03,
        weight=0.20,
        description="Insignificant residual noise",
        provenance=prov,
    )

    valid, quarantined = validator.validate_evidence([item])
    assert len(valid) == 0
    assert len(quarantined) == 1
    assert "below noise floor" in quarantined[0].invalidation_reason
