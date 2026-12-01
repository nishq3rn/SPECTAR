"""
PROJECT SPECTAR - Telemetry Event Repository
Persists and queries operational and diagnostic events in SQLite.
"""

from typing import List, Dict, Any, Optional
import sqlite3
import json

from telemetry.events.event_schema import TelemetryEvent
from backend.app.config.settings import settings


class EventRepository:
    """Manages event persistence in the operational SQLite database."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        self._ensure_table()

    def _ensure_table(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS telemetry_events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    source_mode TEXT NOT NULL,
                    subsystem TEXT NOT NULL,
                    message TEXT NOT NULL,
                    engine_id TEXT NOT NULL,
                    channel TEXT,
                    details_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_evt_ts ON telemetry_events(timestamp);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_evt_sev ON telemetry_events(severity);")

    def save_event(self, event: TelemetryEvent) -> None:
        """Persists a single event."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO telemetry_events (
                    event_id, event_type, severity, timestamp, source_mode,
                    subsystem, message, engine_id, channel, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    event.event_id,
                    event.event_type,
                    event.severity,
                    event.timestamp,
                    event.source_mode,
                    event.subsystem,
                    event.message,
                    event.engine_id,
                    event.channel,
                    json.dumps(event.details),
                ),
            )

    def query_events(
        self,
        severity: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Queries events with optional filtering."""
        query = "SELECT * FROM telemetry_events WHERE 1=1"
        params: List[Any] = []

        if severity:
            query += " AND severity = ?"
            params.append(severity)
        if event_type:
            query += " AND event_type = ?"
            params.append(event_type)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        results = []
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            for row in cursor.fetchall():
                results.append({
                    "event_id": row["event_id"],
                    "event_type": row["event_type"],
                    "severity": row["severity"],
                    "timestamp": row["timestamp"],
                    "source_mode": row["source_mode"],
                    "subsystem": row["subsystem"],
                    "message": row["message"],
                    "engine_id": row["engine_id"],
                    "channel": row["channel"],
                    "details": json.loads(row["details_json"]) if row["details_json"] else {},
                })
        return results

    def get_recent_events(
        self,
        limit: int = 50,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Convenience method for recent event listing."""
        return self.query_events(severity=severity, limit=limit)
