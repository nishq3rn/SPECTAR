"""
Tests for Fault Hypothesis State Transitions, Escalation, and Lifecycle Management.
"""

import pytest
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.hypotheses.hypothesis_validation import HypothesisValidator
from diagnostics.hypotheses.hypothesis_manager import HypothesisManager
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType
from diagnostics.fusion.fusion_engine import FusionResult


def test_hypothesis_state_transitions():
    validator = HypothesisValidator(
        suspected_threshold=0.35,
        evaluating_threshold=0.55,
        confirmed_threshold=0.85,
        min_confirmed_frames=3,
    )

    hyp = FaultHypothesis.create(
        fault_code="FAULT_OIL_PRESS_LOSS",
        fault_name="Oil Delivery Pressure Loss",
        subsystem=SubsystemType.LUBRICATION,
        severity=FaultSeverity.EMERGENCY,
        initial_confidence=0.45,
        timestamp=1.0,
    )
    assert hyp.state == HypothesisState.SUSPECTED

    # Frame 2: Confidence rises to 0.65 -> EVALUATING
    hyp.consecutive_frames_active = 2
    st, note = validator.evaluate_transition(hyp, new_confidence=0.65)
    assert st == HypothesisState.EVALUATING

    # Frame 2 with high confidence 0.90 but only 2 frames -> still EVALUATING (needs 3 frames)
    st, note = validator.evaluate_transition(hyp, new_confidence=0.90)
    assert st == HypothesisState.EVALUATING

    # Frame 3 with high confidence 0.90 -> CONFIRMED_BY_EVIDENCE
    hyp.consecutive_frames_active = 3
    st, note = validator.evaluate_transition(hyp, new_confidence=0.90)
    assert st == HypothesisState.CONFIRMED_BY_EVIDENCE

    # Confidence drops to 0.15 -> DISMISSED
    st, note = validator.evaluate_transition(hyp, new_confidence=0.15)
    assert st == HypothesisState.DISMISSED


def test_hypothesis_manager_lifecycle():
    manager = HypothesisManager()

    # Step 1: Weak fusion result (confidence 0.40) -> Creates SUSPECTED
    res1 = FusionResult(
        target_fault="FAULT_RAD_FOULING",
        fused_confidence=0.40,
        conflict_metric=0.05,
        epistemic_uncertainty=0.05,
        supporting_evidence_count=1,
        conflicting_evidence_count=0,
        primary_driver="Coolant residual",
        evidence_items=[],
    )
    hyps1 = manager.update_with_fusion_results({"FAULT_RAD_FOULING": res1}, timestamp=10.0)
    assert len(hyps1) == 1
    assert hyps1[0].state == HypothesisState.SUSPECTED

    # Step 2: Strong result (confidence 0.88) -> Progresses to EVALUATING (frame 2)
    res2 = FusionResult(
        target_fault="FAULT_RAD_FOULING",
        fused_confidence=0.88,
        conflict_metric=0.02,
        epistemic_uncertainty=0.05,
        supporting_evidence_count=2,
        conflicting_evidence_count=0,
        primary_driver="Coolant residual + AI",
        evidence_items=[],
    )
    hyps2 = manager.update_with_fusion_results({"FAULT_RAD_FOULING": res2}, timestamp=11.0)
    assert hyps2[0].state == HypothesisState.EVALUATING
    assert hyps2[0].consecutive_frames_active == 2

    # Step 3: Sustained strong result -> CONFIRMED_BY_EVIDENCE (frame 3)
    hyps3 = manager.update_with_fusion_results({"FAULT_RAD_FOULING": res2}, timestamp=12.0)
    assert hyps3[0].state == HypothesisState.CONFIRMED_BY_EVIDENCE
    assert hyps3[0].consecutive_frames_active == 3
