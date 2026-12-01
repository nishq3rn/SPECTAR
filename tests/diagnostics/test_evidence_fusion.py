"""
Tests for Multi-Source Evidence Fusion Algorithms (Dempster-Shafer, Bayesian, Hybrid).
"""

import pytest
from diagnostics.fusion.fusion_strategies import (
    DempsterShaferStrategy,
    WeightedBayesianStrategy,
    ConsensusHybridStrategy,
)
from diagnostics.fusion.fusion_engine import DecisionFusionEngine
from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidenceSourceType,
    EvidencePolarity,
    EvidenceProvenance,
)


def create_test_evidence(polarity: EvidencePolarity, confidence: float, weight: float, source: str):
    prov = EvidenceProvenance(source_identifier=source, timestamp=10.0)
    return DiagnosticEvidenceItem.create(
        target_fault="FAULT_RAD_FOULING",
        source_type=EvidenceSourceType.PHYSICS_RESIDUAL,
        polarity=polarity,
        confidence=confidence,
        weight=weight,
        description=f"Evidence from {source}",
        provenance=prov,
    )


def test_dempster_shafer_fusion():
    ds = DempsterShaferStrategy()
    e1 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.80, 0.50, "RES_COOLANT")
    e2 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.70, 0.40, "AI_CLASSIFIER")

    fused_conf, conflict = ds.fuse([e1, e2], prior_confidence=0.05)
    assert fused_conf > 0.55
    assert conflict < 0.10


def test_dempster_shafer_conflict_detection():
    ds = DempsterShaferStrategy()
    # Strong supporting vs strong conflicting
    e1 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.90, 0.60, "PHYSICS")
    e2 = create_test_evidence(EvidencePolarity.CONFLICTING, 0.90, 0.60, "CROSS_SENSOR")

    fused_conf, conflict = ds.fuse([e1, e2], prior_confidence=0.05)
    assert conflict > 0.30  # High conflict detected!


def test_weighted_bayesian_fusion():
    bayes = WeightedBayesianStrategy()
    e1 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.85, 0.50, "PHYSICS")
    e2 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.75, 0.40, "AI")

    posterior, conflict = bayes.fuse([e1, e2], prior_confidence=0.10)
    assert posterior > 0.40


def test_fusion_engine_orchestration():
    engine = DecisionFusionEngine()
    e1 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.90, 0.40, "PHYSICS")
    e2 = create_test_evidence(EvidencePolarity.SUPPORTING, 0.80, 0.30, "AI")

    results = engine.fuse_all_targets([e1, e2])
    assert "FAULT_RAD_FOULING" in results
    res = results["FAULT_RAD_FOULING"]
    assert res.fused_confidence > 0.60
    assert res.supporting_evidence_count == 2
    assert res.conflicting_evidence_count == 0
