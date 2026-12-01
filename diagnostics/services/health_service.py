"""
PROJECT SPECTAR - Engine Health Service
Coordinates continuous engine health indexing, uncertainty estimation,
persistence, and explainable health narratives.
"""

from typing import Dict, List, Optional, Any
import logging

from diagnostics.health.health_assessor import EngineHealthAssessor, default_health_assessor
from diagnostics.health.health_state import EngineHealthAssessment
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis
from diagnostics.history.health_history import HealthHistoryBuffer, default_health_history_buffer
from diagnostics.history.diagnostic_history import (
    DiagnosticHistoryRepository,
    default_diagnostic_history_repo,
)
from diagnostics.explanations.diagnostic_explainer import (
    DiagnosticExplainer,
    default_diagnostic_explainer,
)
from physics.engine.engine_state import EngineOutputs
from telemetry.quality.sensor_quality import ChannelQualityReport

logger = logging.getLogger("spectar.diagnostics.health_service")


class HealthService:
    """Service managing engine health assessments, historical buffers, and explanations."""

    def __init__(
        self,
        assessor: Optional[EngineHealthAssessor] = None,
        history_buffer: Optional[HealthHistoryBuffer] = None,
        history_repo: Optional[DiagnosticHistoryRepository] = None,
        explainer: Optional[DiagnosticExplainer] = None,
    ):
        self.assessor = assessor or default_health_assessor
        self.history_buffer = history_buffer or default_health_history_buffer
        self.history_repo = history_repo or default_diagnostic_history_repo
        self.explainer = explainer or default_diagnostic_explainer

    def assess_and_record(
        self,
        engine_id: str,
        timestamp: float,
        twin_outputs: EngineOutputs,
        active_hypotheses: List[FaultHypothesis],
        quality_reports: Optional[Dict[str, ChannelQualityReport]] = None,
        dataset_domain: str = "AERO_PISTON",
        is_transient: bool = False,
    ) -> EngineHealthAssessment:
        """
        Computes the complete health assessment, stores in memory and database,
        and returns the assessment object.
        """
        assessment = self.assessor.assess_health(
            engine_id=engine_id,
            timestamp=timestamp,
            twin_outputs=twin_outputs,
            active_hypotheses=active_hypotheses,
            quality_reports=quality_reports,
            dataset_domain=dataset_domain,
            is_transient=is_transient,
        )

        # 1. In-memory buffer for real-time graphs
        self.history_buffer.append(assessment)

        # 2. SQLite persistence
        self.history_repo.save_assessment(assessment)

        return assessment

    def get_latest_assessment(self, engine_id: str) -> Optional[EngineHealthAssessment]:
        return self.history_buffer.get_latest(engine_id)

    def explain_latest_assessment(self, engine_id: str) -> Optional[Dict[str, Any]]:
        latest = self.get_latest_assessment(engine_id)
        if not latest:
            # Fallback to database
            db_row = self.history_repo.get_latest_assessment(engine_id)
            if not db_row:
                return None
            return {
                "assessment_id": db_row["assessment_id"],
                "engine_id": db_row["engine_id"],
                "health_index": db_row["health_index"],
                "overall_state": db_row["overall_state"],
                "narrative": db_row["diagnostic_summary"],
                "recommended_action": db_row["recommended_action"],
            }
        return self.explainer.explain_health_assessment(latest)

    def get_history(self, engine_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        # Prefer in-memory buffer if populated
        mem_items = self.history_buffer.get_history(engine_id, limit=limit)
        if mem_items:
            return [m.to_dict() for m in mem_items]
        return self.history_repo.get_assessment_history(engine_id, limit=limit)


default_health_service = HealthService()
