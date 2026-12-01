"""
PROJECT SPECTAR - Decision Fusion Engine
Orchestrates multi-source evidence fusion across all active target fault codes,
generating calibrated posterior diagnostic beliefs.
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging

from diagnostics.evidence.evidence_schema import (
    DiagnosticEvidenceItem,
    EvidencePolarity,
)
from .correlation_management import CorrelationManager, default_correlation_manager
from .fusion_strategies import (
    FusionStrategyBase,
    DempsterShaferStrategy,
    WeightedBayesianStrategy,
    ConsensusHybridStrategy,
)

logger = logging.getLogger("spectar.diagnostics.fusion")


@dataclass
class FusionResult:
    target_fault: str
    fused_confidence: float
    conflict_metric: float
    epistemic_uncertainty: float
    supporting_evidence_count: int
    conflicting_evidence_count: int
    primary_driver: str
    evidence_items: List[DiagnosticEvidenceItem]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target_fault": self.target_fault,
            "fused_confidence": round(self.fused_confidence, 4),
            "conflict_metric": round(self.conflict_metric, 4),
            "epistemic_uncertainty": round(self.epistemic_uncertainty, 4),
            "supporting_evidence_count": self.supporting_evidence_count,
            "conflicting_evidence_count": self.conflicting_evidence_count,
            "primary_driver": self.primary_driver,
            "evidence_items": [e.to_dict() for e in self.evidence_items],
        }


class DecisionFusionEngine:
    """Master multi-source decision fusion processor."""

    def __init__(
        self,
        strategy: Optional[FusionStrategyBase] = None,
        correlation_mgr: Optional[CorrelationManager] = None,
    ):
        self.strategy = strategy or ConsensusHybridStrategy()
        self.correlation_mgr = correlation_mgr or default_correlation_manager

    def fuse_all_targets(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
        domain_penalty: float = 0.0,
    ) -> Dict[str, FusionResult]:
        """
        Groups evidence by target fault, discounts redundant correlations,
        and executes mathematical fusion per fault target.
        """
        # Group by target fault
        targets: Dict[str, List[DiagnosticEvidenceItem]] = {}
        for item in evidence_items:
            if not item.is_valid:
                continue
            targets.setdefault(item.target_fault, []).append(item)

        results: Dict[str, FusionResult] = {}

        for fault_code, items in targets.items():
            # Apply correlation discount
            discounted_items = self.correlation_mgr.discount_redundant_evidence(items)

            # Mathematical fusion
            fused_conf, conflict = self.strategy.fuse(discounted_items, prior_confidence=0.05)

            # Epistemic uncertainty = domain penalty + missing sensor penalty + high conflict
            epistemic = min(1.0, domain_penalty + (conflict * 0.4))
            calibrated_conf = max(0.0, fused_conf * (1.0 - epistemic))

            # Count support vs conflict
            sup_count = sum(1 for e in discounted_items if e.polarity == EvidencePolarity.SUPPORTING)
            con_count = sum(1 for e in discounted_items if e.polarity == EvidencePolarity.CONFLICTING)

            # Find primary driver
            primary = "No definitive evidence"
            best_weight = -1.0
            for e in discounted_items:
                if e.polarity == EvidencePolarity.SUPPORTING and (e.confidence * e.weight) > best_weight:
                    best_weight = e.confidence * e.weight
                    primary = e.description

            results[fault_code] = FusionResult(
                target_fault=fault_code,
                fused_confidence=calibrated_conf,
                conflict_metric=conflict,
                epistemic_uncertainty=epistemic,
                supporting_evidence_count=sup_count,
                conflicting_evidence_count=con_count,
                primary_driver=primary,
                evidence_items=discounted_items,
            )

        return results


default_fusion_engine = DecisionFusionEngine()
