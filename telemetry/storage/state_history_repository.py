"""
PROJECT SPECTAR - Digital Twin State History Repository
Persists versioned digital twin state snapshots and innovation residual trajectories.
"""

from typing import List, Dict, Any, Optional
import sqlite3
import json
import uuid

from backend.app.config.settings import settings


class StateHistoryRepository:
    """Manages digital-twin state snapshot persistence and historical playback queries."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        self._ensure_table()

    def _ensure_table(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS twin_state_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    engine_id TEXT NOT NULL,
                    state_version INTEGER NOT NULL,
                    timestamp REAL NOT NULL,
                    source_mode TEXT NOT NULL,
                    state_vector_json TEXT NOT NULL,
                    residuals_json TEXT NOT NULL,
                    z_scores_json TEXT NOT NULL,
                    health_index REAL NOT NULL,
                    diagnostic_advisory TEXT,
                    validity_status TEXT NOT NULL,
                    is_valid BOOLEAN NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_twin_ts ON twin_state_snapshots(timestamp);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_twin_ver ON twin_state_snapshots(engine_id, state_version);")

    def save_snapshot(
        self,
        engine_id: str,
        state_version: int,
        timestamp: float,
        source_mode: str,
        state_dict: Dict[str, Any],
        residuals: Dict[str, float],
        z_scores: Dict[str, float],
        health_index: float,
        diagnostic_advisory: str,
        validity_status: str,
        is_valid: bool,
    ) -> str:
        """Stores a persistent twin state snapshot."""
        snapshot_id = f"SNAP_{uuid.uuid4().hex[:12].upper()}"

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO twin_state_snapshots (
                    snapshot_id, engine_id, state_version, timestamp, source_mode,
                    state_vector_json, residuals_json, z_scores_json, health_index,
                    diagnostic_advisory, validity_status, is_valid
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    snapshot_id,
                    engine_id,
                    state_version,
                    timestamp,
                    source_mode,
                    json.dumps(state_dict),
                    json.dumps(residuals),
                    json.dumps(z_scores),
                    health_index,
                    diagnostic_advisory,
                    validity_status,
                    1 if is_valid else 0,
                ),
            )
        return snapshot_id

    def get_latest_snapshot(self, engine_id: str = "AE330_SN_001") -> Optional[Dict[str, Any]]:
        """Retrieves the most recent twin state snapshot."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM twin_state_snapshots WHERE engine_id = ? ORDER BY state_version DESC LIMIT 1;",
                (engine_id,),
            )
            row = cursor.fetchone()
            if not row:
                return None

            return {
                "snapshot_id": row["snapshot_id"],
                "engine_id": row["engine_id"],
                "state_version": row["state_version"],
                "timestamp": row["timestamp"],
                "source_mode": row["source_mode"],
                "state": json.loads(row["state_vector_json"]),
                "residuals": json.loads(row["residuals_json"]),
                "z_scores": json.loads(row["z_scores_json"]),
                "health_index": row["health_index"],
                "diagnostic_advisory": row["diagnostic_advisory"],
                "validity_status": row["validity_status"],
                "is_valid": bool(row["is_valid"]),
            }

    def get_trajectory(
        self,
        engine_id: str = "AE330_SN_001",
        start_version: Optional[int] = None,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        """Retrieves sequential snapshots for trajectory replay."""
        query = "SELECT * FROM twin_state_snapshots WHERE engine_id = ?"
        params: List[Any] = [engine_id]

        if start_version is not None:
            query += " AND state_version >= ?"
            params.append(start_version)

        query += " ORDER BY state_version ASC LIMIT ?"
        params.append(limit)

        results = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                results.append({
                    "state_version": row["state_version"],
                    "timestamp": row["timestamp"],
                    "state": json.loads(row["state_vector_json"]),
                    "residuals": json.loads(row["residuals_json"]),
                    "health_index": row["health_index"],
                })
        return results

    def get_recent_snapshots(self, limit: int = 50, engine_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieves recent state snapshots in reverse chronological order."""
        query = "SELECT * FROM twin_state_snapshots"
        params: List[Any] = []
        if engine_id:
            query += " WHERE engine_id = ?"
            params.append(engine_id)
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        results = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                results.append({
                    "snapshot_id": row["snapshot_id"],
                    "engine_id": row["engine_id"],
                    "state_version": row["state_version"],
                    "timestamp": row["timestamp"],
                    "source_mode": row["source_mode"],
                    "health_index": row["health_index"],
                    "diagnostic_advisory": row["diagnostic_advisory"],
                    "validity_status": row["validity_status"],
                    "is_valid": bool(row["is_valid"]),
                    "state": json.loads(row["state_vector_json"]),
                    "residuals": json.loads(row["residuals_json"]),
                    "z_scores": json.loads(row["z_scores_json"]),
                })
        return results
