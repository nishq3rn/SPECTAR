"""
PROJECT SPECTAR - Diagnostic History Repository
Persists and retrieves EngineHealthAssessments and active/historical FaultHypotheses
using SQLite with WAL mode and indexing for rapid dashboard queries.
"""

from typing import List, Dict, Any, Optional
import sqlite3
import json
import logging
from pathlib import Path

from backend.app.config.settings import settings
from diagnostics.health.health_state import EngineHealthAssessment, EngineHealthState, SubsystemHealthScore
from diagnostics.hypotheses.fault_hypothesis import FaultHypothesis, HypothesisState
from diagnostics.taxonomy.fault_registry import FaultSeverity, SubsystemType

logger = logging.getLogger("spectar.diagnostics.history")


class DiagnosticHistoryRepository:
    """Manages SQLite persistence for health assessments and fault hypotheses."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        # Ensure parent dir exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._ensure_tables()

    def _ensure_tables(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            # 1. Health Assessments Table
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS health_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    engine_id TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    health_index REAL NOT NULL,
                    overall_state TEXT NOT NULL,
                    degradation_velocity REAL NOT NULL,
                    uncertainty_bounds_json TEXT NOT NULL,
                    subsystem_scores_json TEXT NOT NULL,
                    diagnostic_summary TEXT NOT NULL,
                    recommended_action TEXT NOT NULL,
                    provenance_reference_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_health_engine_ts ON health_assessments(engine_id, timestamp);")

            # 2. Diagnostic Hypotheses Table
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS diagnostic_hypotheses (
                    hypothesis_id TEXT PRIMARY KEY,
                    engine_id TEXT NOT NULL,
                    fault_code TEXT NOT NULL,
                    fault_name TEXT NOT NULL,
                    subsystem TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    state TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    peak_confidence REAL NOT NULL,
                    first_detected_timestamp REAL NOT NULL,
                    last_updated_timestamp REAL NOT NULL,
                    consecutive_frames INTEGER NOT NULL,
                    supporting_evidence_json TEXT,
                    conflicting_evidence_json TEXT,
                    recommended_action TEXT,
                    notes_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_hyp_engine_state ON diagnostic_hypotheses(engine_id, state);")

    def save_assessment(self, assessment: EngineHealthAssessment) -> None:
        """Persists health assessment to SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO health_assessments (
                    assessment_id, engine_id, timestamp, health_index,
                    overall_state, degradation_velocity, uncertainty_bounds_json,
                    subsystem_scores_json, diagnostic_summary, recommended_action,
                    provenance_reference_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assessment.assessment_id,
                    assessment.engine_id,
                    assessment.timestamp,
                    assessment.health_index,
                    assessment.overall_state.value,
                    assessment.degradation_velocity_per_min,
                    json.dumps(assessment.uncertainty_bounds),
                    json.dumps({k: v.to_dict() for k, v in assessment.subsystem_scores.items()}),
                    assessment.diagnostic_summary,
                    assessment.recommended_action,
                    json.dumps(assessment.provenance_reference),
                ),
            )

    def save_hypothesis(self, engine_id: str, hypothesis: FaultHypothesis) -> None:
        """Persists fault hypothesis state to SQLite."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO diagnostic_hypotheses (
                    hypothesis_id, engine_id, fault_code, fault_name,
                    subsystem, severity, state, confidence, peak_confidence,
                    first_detected_timestamp, last_updated_timestamp,
                    consecutive_frames, supporting_evidence_json,
                    conflicting_evidence_json, recommended_action, notes_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hypothesis.hypothesis_id,
                    engine_id,
                    hypothesis.fault_code,
                    hypothesis.fault_name,
                    hypothesis.subsystem.value,
                    hypothesis.severity.value,
                    hypothesis.state.value,
                    hypothesis.confidence,
                    hypothesis.peak_confidence,
                    hypothesis.first_detected_timestamp,
                    hypothesis.last_updated_timestamp,
                    hypothesis.consecutive_frames_active,
                    json.dumps([e.to_dict() for e in hypothesis.supporting_evidence]),
                    json.dumps([e.to_dict() for e in hypothesis.conflicting_evidence]),
                    hypothesis.recommended_action,
                    json.dumps(hypothesis.notes),
                ),
            )

    def get_latest_assessment(self, engine_id: str) -> Optional[Dict[str, Any]]:
        """Queries the latest assessment for a given engine."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM health_assessments
                WHERE engine_id = ?
                ORDER BY timestamp DESC LIMIT 1
                """,
                (engine_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None
            return {
                "assessment_id": row["assessment_id"],
                "engine_id": row["engine_id"],
                "timestamp": row["timestamp"],
                "health_index": row["health_index"],
                "overall_state": row["overall_state"],
                "degradation_velocity": row["degradation_velocity"],
                "uncertainty_bounds": json.loads(row["uncertainty_bounds_json"]),
                "subsystem_scores": json.loads(row["subsystem_scores_json"]),
                "diagnostic_summary": row["diagnostic_summary"],
                "recommended_action": row["recommended_action"],
                "provenance_reference": json.loads(row["provenance_reference_json"] or "{}"),
            }

    def get_assessment_history(self, engine_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Queries historical assessments for trend plotting."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM health_assessments
                WHERE engine_id = ?
                ORDER BY timestamp ASC LIMIT ?
                """,
                (engine_id, limit),
            )
            rows = cursor.fetchall()
            return [
                {
                    "assessment_id": r["assessment_id"],
                    "engine_id": r["engine_id"],
                    "timestamp": r["timestamp"],
                    "health_index": r["health_index"],
                    "overall_state": r["overall_state"],
                    "degradation_velocity": r["degradation_velocity"],
                    "uncertainty_bounds": json.loads(r["uncertainty_bounds_json"]),
                    "subsystem_scores": json.loads(r["subsystem_scores_json"]),
                    "diagnostic_summary": r["diagnostic_summary"],
                    "recommended_action": r["recommended_action"],
                }
                for r in rows
            ]

    def get_active_hypotheses(self, engine_id: str) -> List[Dict[str, Any]]:
        """Queries hypotheses that are not DISMISSED."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT * FROM diagnostic_hypotheses
                WHERE engine_id = ? AND state != 'DISMISSED'
                ORDER BY confidence DESC
                """,
                (engine_id,),
            )
            rows = cursor.fetchall()
            return [
                {
                    "hypothesis_id": r["hypothesis_id"],
                    "fault_code": r["fault_code"],
                    "fault_name": r["fault_name"],
                    "subsystem": r["subsystem"],
                    "severity": r["severity"],
                    "state": r["state"],
                    "confidence": r["confidence"],
                    "peak_confidence": r["peak_confidence"],
                    "first_detected_timestamp": r["first_detected_timestamp"],
                    "last_updated_timestamp": r["last_updated_timestamp"],
                    "consecutive_frames": r["consecutive_frames"],
                    "recommended_action": r["recommended_action"],
                    "notes": json.loads(r["notes_json"] or "[]"),
                }
                for r in rows
            ]


default_diagnostic_history_repo = DiagnosticHistoryRepository()
