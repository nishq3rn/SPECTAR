"""
PROJECT SPECTAR - Evidence Fusion Strategies
Implements mathematical frameworks for combining multi-source evidence:
Dempster-Shafer evidential reasoning, Bayesian log-odds updating, and consensus weighting.
"""

from typing import List, Dict, Tuple, Optional
import math
from diagnostics.evidence.evidence_schema import DiagnosticEvidenceItem, EvidencePolarity


class FusionStrategyBase:
    """Base interface for mathematical evidence fusion."""

    def fuse(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        prior_confidence: float = 0.05,
    ) -> Tuple[float, float]:
        """
        Computes (fused_confidence, conflict_metric).
        """
        raise NotImplementedError


class DempsterShaferStrategy(FusionStrategyBase):
    """
    Dempster-Shafer theory of evidence combination.
    Mass functions over frame of discernment Theta = {Fault, NotFault}.
    m(F) = supporting mass, m(~F) = conflicting mass, m(Theta) = epistemic uncertainty.
    """

    def fuse(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        prior_confidence: float = 0.05,
    ) -> Tuple[float, float]:
        if not evidence_items:
            return prior_confidence, 0.0

        # Initial mass distribution with prior
        m_F = prior_confidence
        m_notF = 0.0
        m_theta = 1.0 - m_F

        total_conflict = 0.0

        for item in evidence_items:
            # Basic belief assignment for incoming item
            # Effective mass proportional to confidence and normalized weight
            eff_mass = min(0.95, item.confidence * item.weight)

            if item.polarity == EvidencePolarity.SUPPORTING:
                m2_F = eff_mass
                m2_notF = 0.0
                m2_theta = 1.0 - m2_F
            elif item.polarity == EvidencePolarity.CONFLICTING:
                m2_F = 0.0
                m2_notF = eff_mass
                m2_theta = 1.0 - m2_notF
            else:
                m2_F = 0.0
                m2_notF = 0.0
                m2_theta = 1.0

            # Dempster's rule of combination
            # Conflict K = m1(F)*m2(~F) + m1(~F)*m2(F)
            K = (m_F * m2_notF) + (m_notF * m2_F)
            total_conflict += K

            denominator = 1.0 - K
            if denominator <= 1e-6:
                # Total contradiction! High conflict, fallback to conservative balance
                m_F = 0.5 * (m_F + m2_F)
                m_notF = 0.5 * (m_notF + m2_notF)
                m_theta = 1.0 - (m_F + m_notF)
                continue

            new_m_F = ((m_F * m2_F) + (m_F * m2_theta) + (m_theta * m2_F)) / denominator
            new_m_notF = ((m_notF * m2_notF) + (m_notF * m2_theta) + (m_theta * m2_notF)) / denominator
            new_m_theta = (m_theta * m2_theta) / denominator

            m_F = max(0.0, min(1.0, new_m_F))
            m_notF = max(0.0, min(1.0, new_m_notF))
            m_theta = max(0.0, min(1.0, new_m_theta))

        return m_F, min(1.0, total_conflict)


class WeightedBayesianStrategy(FusionStrategyBase):
    """
    Bayesian log-odds updating with evidence weight attenuation.
    Odds(H|E) = Odds(H) * Product(Likelihood_Ratio_i ^ weight_i).
    """

    def fuse(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        prior_confidence: float = 0.05,
    ) -> Tuple[float, float]:
        if not evidence_items:
            return prior_confidence, 0.0

        p = max(0.01, min(0.99, prior_confidence))
        log_odds = math.log(p / (1.0 - p))
        conflict_accum = 0.0

        for item in evidence_items:
            # Map confidence [0, 1] to Bayes factor
            if item.polarity == EvidencePolarity.SUPPORTING:
                lr = 1.0 + (item.confidence * 9.0) # LR between 1.0 and 10.0
            elif item.polarity == EvidencePolarity.CONFLICTING:
                lr = 1.0 / (1.0 + (item.confidence * 9.0))
                conflict_accum += item.confidence
            else:
                lr = 1.0

            log_lr = math.log(lr) * item.weight
            log_odds += log_lr

        # Convert back to probability
        odds = math.exp(max(-10.0, min(10.0, log_odds)))
        posterior = odds / (1.0 + odds)
        return posterior, min(1.0, conflict_accum / max(1, len(evidence_items)))


class ConsensusHybridStrategy(FusionStrategyBase):
    """
    Industrial hybrid consensus combining weighted positive evidence,
    subtracting conflicting evidence penalties, and capping epistemic uncertainty.
    """

    def fuse(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        prior_confidence: float = 0.05,
    ) -> Tuple[float, float]:
        if not evidence_items:
            return prior_confidence, 0.0

        supporting_scores = []
        conflicting_scores = []
        total_weight = 0.0

        for item in evidence_items:
            if item.polarity == EvidencePolarity.SUPPORTING:
                supporting_scores.append(item.confidence * item.weight)
                total_weight += item.weight
            elif item.polarity == EvidencePolarity.CONFLICTING:
                conflicting_scores.append(item.confidence * item.weight)
                total_weight += item.weight

        sum_support = sum(supporting_scores)
        sum_conflict = sum(conflicting_scores)

        if total_weight <= 0.0:
            return prior_confidence, 0.0

        # Weighted positive evidence
        raw_score = sum_support / total_weight
        # Conflicting deduction
        conflict_ratio = sum_conflict / total_weight
        fused = max(0.0, raw_score - (conflict_ratio * 0.7))

        # Smooth blending with prior
        blended = (fused * 0.85) + (prior_confidence * 0.15)
        return min(1.0, max(0.0, blended)), conflict_ratio
