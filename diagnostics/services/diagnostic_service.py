"""
PROJECT SPECTAR - Unified Diagnostic Service
Coordinates the end-to-end multi-source diagnostic pipeline:
gating -> evidence collection -> fusion -> hypotheses -> alerts -> persistence.
"""

from typing import Dict, List, Optional, Any, Set
import logging
import time

from diagnostics.evidence.evidence_collector import EvidenceCollector, default_evidence_collector
from diagnostics.evidence.evidence_validator import EvidenceValidator, default_evidence_validator
from diagnostics.evidence.evidence_schema import DiagnosticEvidenceItem
from diagnostics.fusion.fusion_engine import DecisionFusionEngine, default_fusion_engine, FusionResult
from diagnostics.hypotheses.hypothesis_manager import HypothesisManager, default_hypothesis_manager
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis
from diagnostics.alerts.alert_manager import AlertManager, default_alert_manager
from diagnostics.alerts.event_lifecycle import DiagnosticAlert
from diagnostics.history.diagnostic_history import (
    DiagnosticHistoryRepository,
    default_diagnostic_history_repo,
)
from physics.engine.engine_state import EngineOutputs
from telemetry.quality.sensor_quality import ChannelQualityReport
from ml.models.base_model import PredictionOutput

logger = logging.getLogger("spectar.diagnostics.service")


class DiagnosticService:
    """Master service interface for Project SPECTAR Intelligent Fault Diagnosis."""

    def __init__(
        self,
        collector: Optional[EvidenceCollector] = None,
        validator: Optional[EvidenceValidator] = None,
        fusion_engine: Optional[DecisionFusionEngine] = None,
        hypothesis_mgr: Optional[HypothesisManager] = None,
        alert_mgr: Optional[AlertManager] = None,
        history_repo: Optional[DiagnosticHistoryRepository] = None,
    ):
        self.collector = collector or default_evidence_collector
        self.validator = validator or default_evidence_validator
        self.fusion_engine = fusion_engine or default_fusion_engine
        self.hypothesis_mgr = hypothesis_mgr or default_hypothesis_manager
        self.alert_mgr = alert_mgr or default_alert_manager
        self.history_repo = history_repo or default_diagnostic_history_repo

    def evaluate_frame(
        self,
        engine_id: str,
        timestamp: float,
        twin_outputs: EngineOutputs,
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
        predictions: Optional[Dict[str, PredictionOutput]] = None,
        features: Optional[Dict[str, float]] = None,
        dataset_domain: str = "AERO_PISTON",
        ground_truth_faults: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Executes one complete diagnostic cycle for an engine observation frame.
        """
        q_reports = quality_reports or {}
        preds = predictions or {}
        feats = features or {}

        # 1. Collect raw evidence
        evidence_items: List[DiagnosticEvidenceItem] = []
        # A. From sensor quality
        evidence_items.extend(
            self.collector.collect_from_sensor_quality(q_reports, timestamp, domain=dataset_domain)
        )
        # B. From physics observer residuals
        evidence_items.extend(
            self.collector.collect_from_physics_twin(twin_outputs, domain=dataset_domain)
        )
        # C. From AI predictions
        evidence_items.extend(
            self.collector.collect_from_ai_predictions(preds, feats, timestamp, domain=dataset_domain)
        )

        # 2. Validate evidence (Apply Sensor Quality Gating & Domain Firewall)
        valid_items, quarantined_items = self.validator.validate_evidence(
            evidence_items=evidence_items,
            quality_reports=q_reports,
            operational_domain=dataset_domain,
        )

        # 3. Fuse multi-source evidence
        domain_penalty = 0.35 if ("AUTOMOTIVE" in dataset_domain or "MARINE" in dataset_domain) else 0.0
        fusion_results = self.fusion_engine.fuse_all_targets(valid_items, domain_penalty=domain_penalty)

        # 4. Update Fault Hypotheses
        active_hypotheses = self.hypothesis_mgr.update_with_fusion_results(
            fusion_results=fusion_results,
            timestamp=timestamp,
            ground_truth_faults=ground_truth_faults,
        )

        # 5. Synchronize Alerts
        alerts = self.alert_mgr.sync_hypotheses(
            engine_id=engine_id,
            timestamp=timestamp,
            active_hypotheses=active_hypotheses,
        )

        # 6. Persist active hypotheses to database
        for hyp in active_hypotheses:
            self.history_repo.save_hypothesis(engine_id, hyp)

        return {
            "engine_id": engine_id,
            "timestamp": timestamp,
            "valid_evidence_count": len(valid_items),
            "quarantined_evidence_count": len(quarantined_items),
            "fusion_results": {k: v.to_dict() for k, v in fusion_results.items()},
            "active_hypotheses": [h.to_dict() for h in active_hypotheses],
            "active_alerts": [a.to_dict() for a in alerts],
            "quarantined_evidence": [q.to_dict() for q in quarantined_items],
        }

    def get_active_hypotheses(self) -> List[FaultHypothesis]:
        return self.hypothesis_mgr.get_active_hypotheses()

    def get_active_alerts(self) -> List[DiagnosticAlert]:
        return self.alert_mgr.get_active_alerts()


default_diagnostic_service = DiagnosticService()
