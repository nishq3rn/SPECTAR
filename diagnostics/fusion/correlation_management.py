"""
PROJECT SPECTAR - Evidence Correlation Management
Prevents double-counting when fusing evidence from coupled thermodynamic channels,
or between physics models and machine learning classifiers trained on identical features.
"""

from typing import Dict, List, Tuple
from diagnostics.evidence.evidence_schema import DiagnosticEvidenceItem, EvidenceSourceType


class CorrelationManager:
    """Calculates discount factors for correlated diagnostic evidence."""

    def __init__(self):
        # Discount matrix between pairs of evidence sources
        self.correlation_factors: Dict[Tuple[str, str], float] = {
            ("coolant_temperature_c", "oil_temperature_c"): 0.35,  # Strong thermal coupling
            ("manifold_pressure_bar", "air_mass_flow_kg_s"): 0.40, # Fluid dynamics coupling
            ("PHYSICS_RESIDUAL", "AI_FAULT_CLASSIFIER"): 0.30,      # Overlapping predictive basis
            ("AI_FAULT_CLASSIFIER", "AI_ANOMALY_DETECTOR"): 0.45,  # Shared feature space
        }

    def discount_redundant_evidence(
        self,
        evidence_items: List[DiagnosticEvidenceItem],
    ) -> List[DiagnosticEvidenceItem]:
        """
        Applies a redundancy discount factor to subsequent evidence items
        that share high mutual correlation with prior accepted evidence.
        """
        if len(evidence_items) <= 1:
            return evidence_items

        discounted_items: List[DiagnosticEvidenceItem] = []
        seen_features: Dict[str, float] = {}
        seen_source_types: Dict[EvidenceSourceType, float] = {}

        for item in evidence_items:
            discount = 1.0

            # 1. Source-type cross-correlation discount
            for s_type, prev_weight in seen_source_types.items():
                pair_key = (s_type.value, item.source_type.value)
                pair_key_rev = (item.source_type.value, s_type.value)
                factor = self.correlation_factors.get(pair_key) or self.correlation_factors.get(pair_key_rev, 0.0)
                discount *= (1.0 - factor * 0.5)

            # 2. Channel/feature cross-correlation discount
            for feat in item.provenance.feature_names:
                for seen_feat in seen_features:
                    feat_pair = (seen_feat, feat)
                    feat_pair_rev = (feat, seen_feat)
                    factor = self.correlation_factors.get(feat_pair) or self.correlation_factors.get(feat_pair_rev, 0.0)
                    discount *= (1.0 - factor * 0.5)

            # Clamp discount
            discount = max(0.40, min(1.0, discount))

            # Apply discount to effective weight
            item.weight = item.weight * discount

            # Record seen metadata
            seen_source_types[item.source_type] = item.weight
            for feat in item.provenance.feature_names:
                seen_features[feat] = item.weight

            discounted_items.append(item)

        return discounted_items


default_correlation_manager = CorrelationManager()
