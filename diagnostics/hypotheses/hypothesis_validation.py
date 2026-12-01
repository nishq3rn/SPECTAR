"""
PROJECT SPECTAR - Fault Hypothesis Validation & Escalation Logic
Enforces rigorous multi-frame verification before advancing fault hypotheses.
"""

from typing import Tuple, List, Optional
from .fault_hypothesis import FaultHypothesis, HypothesisState


class HypothesisValidator:
    """Validates state transitions and escalation criteria for fault hypotheses."""

    def __init__(
        self,
        suspected_threshold: float = 0.35,
        evaluating_threshold: float = 0.55,
        confirmed_threshold: float = 0.85,
        dismissal_threshold: float = 0.25,
        min_confirmed_frames: int = 3,
    ):
        self.suspected_threshold = suspected_threshold
        self.evaluating_threshold = evaluating_threshold
        self.confirmed_threshold = confirmed_threshold
        self.dismissal_threshold = dismissal_threshold
        self.min_confirmed_frames = min_confirmed_frames

    def evaluate_transition(
        self,
        hypothesis: FaultHypothesis,
        new_confidence: float,
        has_ground_truth_confirmation: bool = False,
    ) -> Tuple[HypothesisState, Optional[str]]:
        """
        Computes the next hypothesis state based on confidence, persistence, and conflicting evidence.
        Returns: (next_state, rationale_note)
        """
        # Ground truth override
        if has_ground_truth_confirmation:
            return HypothesisState.CONFIRMED_BY_GROUND_TRUTH, "Confirmed via explicit ground truth verification."

        conf = new_confidence
        frames = hypothesis.consecutive_frames_active

        # Check for dismissal
        if conf < self.dismissal_threshold:
            return HypothesisState.DISMISSED, f"Confidence dropped to {conf:.1%} below dismissal floor ({self.dismissal_threshold:.1%})."

        # Check conflicting evidence dominance
        if len(hypothesis.conflicting_evidence) > 2 * max(1, len(hypothesis.supporting_evidence)):
            return HypothesisState.DISMISSED, "Conflicting physical evidence heavily outweighs supporting indicators."

        # Escalation to CONFIRMED_BY_EVIDENCE
        if conf >= self.confirmed_threshold and frames >= self.min_confirmed_frames:
            return (
                HypothesisState.CONFIRMED_BY_EVIDENCE,
                f"Multi-source convergence sustained across {frames} frames with confidence {conf:.1%}.",
            )

        # Escalation to EVALUATING
        if conf >= self.evaluating_threshold:
            return (
                HypothesisState.EVALUATING,
                f"Confidence {conf:.1%} exceeds evaluating threshold ({self.evaluating_threshold:.1%}). Under temporal validation.",
            )

        # Retain SUSPECTED
        if conf >= self.suspected_threshold:
            return (
                HypothesisState.SUSPECTED,
                f"Sustained suspect confidence at {conf:.1%}.",
            )

        return HypothesisState.DISMISSED, "Evidence decayed below threshold."


default_hypothesis_validator = HypothesisValidator()
