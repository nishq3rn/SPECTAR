"""
PROJECT SPECTAR - Fault Hypothesis Manager
Maintains and updates the registry of active diagnostic hypotheses over time.
"""

from typing import Dict, List, Optional, Any
import logging

from .fault_hypothesis import FaultHypothesis, HypothesisState
from .hypothesis_validation import HypothesisValidator, default_hypothesis_validator
from diagnostics.fusion.fusion_engine import FusionResult
from diagnostics.taxonomy.fault_registry import (
    FaultRegistry,
    default_fault_registry,
    FaultSeverity,
    SubsystemType,
)

logger = logging.getLogger("spectar.diagnostics.hypotheses")


class HypothesisManager:
    """Stateful coordinator of evolving fault hypotheses."""

    def __init__(
        self,
        validator: Optional[HypothesisValidator] = None,
        registry: Optional[FaultRegistry] = None,
    ):
        self.validator = validator or default_hypothesis_validator
        self.registry = registry or default_fault_registry
        self.active_hypotheses: Dict[str, FaultHypothesis] = {}
        self.history: List[FaultHypothesis] = []

    def update_with_fusion_results(
        self,
        fusion_results: Dict[str, FusionResult],
        timestamp: float,
        ground_truth_faults: Optional[List[str]] = None,
    ) -> List[FaultHypothesis]:
        """
        Ingests multi-source fusion results for the current time frame,
        creating new hypotheses or updating existing ones.
        """
        gt_set = set(ground_truth_faults or [])
        updated_hypotheses: List[FaultHypothesis] = []

        for fault_code, result in fusion_results.items():
            conf = result.fused_confidence
            f_def = self.registry.get(fault_code)
            fault_name = f_def.name if f_def else fault_code
            subsystem = f_def.subsystem if f_def else SubsystemType.MECHANICAL
            severity = f_def.severity if f_def else FaultSeverity.WARNING
            action = f_def.recommended_action if f_def else "Inspect engine state."

            has_gt = fault_code in gt_set

            if fault_code in self.active_hypotheses:
                # Update existing hypothesis
                hyp = self.active_hypotheses[fault_code]
                hyp.consecutive_frames_active += 1
                hyp.last_updated_timestamp = timestamp
                hyp.confidence = conf
                hyp.peak_confidence = max(hyp.peak_confidence, conf)
                hyp.supporting_evidence = [e for e in result.evidence_items if e.polarity.value == "SUPPORTING"]
                hyp.conflicting_evidence = [e for e in result.evidence_items if e.polarity.value == "CONFLICTING"]

                # Evaluate state transition
                next_state, note = self.validator.evaluate_transition(hyp, conf, has_gt)
                if next_state != hyp.state:
                    hyp.notes.append(f"Transition: {hyp.state.value} -> {next_state.value}. {note}")
                    hyp.state = next_state

                if hyp.state == HypothesisState.DISMISSED:
                    # Move to history and remove from active
                    self.history.append(hyp)
                    del self.active_hypotheses[fault_code]
                else:
                    updated_hypotheses.append(hyp)
            else:
                # Potential new hypothesis
                if conf >= self.validator.suspected_threshold or has_gt:
                    hyp = FaultHypothesis.create(
                        fault_code=fault_code,
                        fault_name=fault_name,
                        subsystem=subsystem,
                        severity=severity,
                        initial_confidence=conf,
                        timestamp=timestamp,
                        evidence=result.evidence_items,
                        recommended_action=action,
                    )
                    if has_gt:
                        hyp.state = HypothesisState.CONFIRMED_BY_GROUND_TRUTH
                        hyp.notes.append("Directly confirmed via ground truth annotation.")

                    self.active_hypotheses[fault_code] = hyp
                    updated_hypotheses.append(hyp)

        return updated_hypotheses

    def get_active_hypotheses(self) -> List[FaultHypothesis]:
        return list(self.active_hypotheses.values())

    def clear(self):
        self.active_hypotheses.clear()
        self.history.clear()


default_hypothesis_manager = HypothesisManager()
