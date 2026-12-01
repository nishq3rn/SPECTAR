"""
PROJECT SPECTAR - Telemetry Storage Repository
Provides async and sync SQLite persistence for raw and normalized observations.
"""

from typing import List, Dict, Any, Optional
import sqlite3
import json
import time

from telemetry.ingestion.message_parser import TelemetryMessage
from backend.app.config.settings import settings


class TelemetryRepository:
    """Manages telemetry persistence into SQLite observations table."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        self._ensure_table()

    def _ensure_table(self) -> None:
        """Creates table if not present."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS telemetry_observations (
                    message_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    source_mode TEXT NOT NULL,
                    engine_id TEXT NOT NULL,
                    recording_id TEXT,
                    sequence_number INTEGER,
                    timestamp REAL NOT NULL,
                    ingestion_timestamp REAL NOT NULL,
                    canonical_payload_json TEXT NOT NULL,
                    raw_payload_json TEXT NOT NULL,
                    units_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_obs_ts ON telemetry_observations(timestamp);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_obs_engine ON telemetry_observations(engine_id, timestamp);")

    def save_message(self, message: TelemetryMessage) -> None:
        """Stores a single normalized telemetry observation."""
        self.save_batch([message])

    def save_batch(self, messages: List[TelemetryMessage]) -> None:
        """Stores a batch of telemetry observations within a single transaction."""
        if not messages:
            return

        records = [
            (
                m.message_id,
                m.source_id,
                m.source_mode,
                m.engine_id,
                m.recording_id,
                m.sequence_number,
                m.timestamp,
                m.ingestion_timestamp,
                json.dumps(m.payload),
                json.dumps(m.raw_payload),
                json.dumps(m.units),
            )
            for m in messages
        ]

        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO telemetry_observations (
                    message_id, source_id, source_mode, engine_id, recording_id,
                    sequence_number, timestamp, ingestion_timestamp,
                    canonical_payload_json, raw_payload_json, units_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                records,
            )

    def query_observations(
        self,
        engine_id: str = "AE330_SN_001",
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        """Retrieves historical observations by engine and time range."""
        query = "SELECT * FROM telemetry_observations WHERE engine_id = ?"
        params: List[Any] = [engine_id]

        if start_time is not None:
            query += " AND timestamp >= ?"
            params.append(start_time)
        if end_time is not None:
            query += " AND timestamp <= ?"
            params.append(end_time)

        query += " ORDER BY timestamp ASC LIMIT ?"
        params.append(limit)

        results = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                results.append({
                    "message_id": row["message_id"],
                    "source_id": row["source_id"],
                    "source_mode": row["source_mode"],
                    "engine_id": row["engine_id"],
                    "timestamp": row["timestamp"],
                    "payload": json.loads(row["canonical_payload_json"]),
                    "units": json.loads(row["units_json"]) if row["units_json"] else {},
                })
        return results

    def get_recent_observations(
        self,
        limit: int = 50,
        engine_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieves recent observations in reverse chronological order."""
        query = "SELECT * FROM telemetry_observations"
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
                    "message_id": row["message_id"],
                    "source_id": row["source_id"],
                    "source_mode": row["source_mode"],
                    "engine_id": row["engine_id"],
                    "timestamp": row["timestamp"],
                    "canonical_payload": json.loads(row["canonical_payload_json"]),
                    "raw_payload": json.loads(row["raw_payload_json"]),
                    "units": json.loads(row["units_json"]) if row["units_json"] else {},
                })
        return results
