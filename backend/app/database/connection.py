"""
Project SPECTAR - Database Connection Management
=================================================
Async connection lifecycle, connection pooling, migrations, and health checks.
"""

import os
import time
import aiosqlite
import logging
from typing import AsyncGenerator, Dict, Any, Optional
from backend.app.config.settings import settings
from backend.app.database.schema import INIT_STATEMENTS, SCHEMA_VERSION

logger = logging.getLogger("spectar.db")


class DatabaseManager:
    """Manages asynchronous SQLite operational database lifecycle."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.SPECTAR_SQLITE_PATH
        self._is_initialized = False

    async def initialize(self) -> None:
        """Creates directory and initializes schema tables if not present."""
        db_dir = os.path.dirname(os.path.abspath(self.db_path))
        os.makedirs(db_dir, exist_ok=True)

        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA journal_mode=WAL;")
            await db.execute("PRAGMA synchronous=NORMAL;")
            for stmt in INIT_STATEMENTS:
                await db.execute(stmt)
            # Record schema version
            await db.execute(
                "INSERT OR REPLACE INTO system_metadata (key, value) VALUES (?, ?)",
                ("schema_version", str(SCHEMA_VERSION))
            )
            # Seed baseline engine configuration if empty
            async with db.execute("SELECT COUNT(*) FROM engine_configs") as cursor:
                count = (await cursor.fetchone())[0]
                if count == 0:
                    await db.execute(
                        """
                        INSERT INTO engine_configs (
                            config_id, engine_model, regulatory_tcds, displacement_cm3,
                            rated_power_hp, max_takeoff_rpm, max_continuous_rpm,
                            min_oil_pressure_bar, max_oil_pressure_bar, max_oil_temp_c,
                            max_coolant_temp_c, is_active
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            "cfg_ae330_baseline",
                            settings.SPECTAR_TARGET_ENGINE,
                            settings.SPECTAR_TARGET_ENGINE_CERT,
                            1991, 180.0, 3880, 3880,
                            2.5, 6.5, 140.0, 105.0, 1
                        )
                    )
            await db.commit()

        self._is_initialized = True
        logger.info(
            "SPECTAR operational database initialized",
            extra={"subsystem": "DATABASE", "extra_data": {"path": self.db_path, "schema_version": SCHEMA_VERSION}}
        )

    async def get_connection(self) -> aiosqlite.Connection:
        """Returns a connection instance for query execution, ensuring initialization."""
        if not self._is_initialized:
            await self.initialize()
        return await aiosqlite.connect(self.db_path)

    async def check_health(self) -> Dict[str, Any]:
        """Executes lightweight ping to verify database responsiveness."""
        t0 = time.perf_counter()
        try:
            if not self._is_initialized:
                await self.initialize()

            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                async with db.execute("SELECT 1 AS ping") as cursor:
                    row = await cursor.fetchone()
                    if not row or row["ping"] != 1:
                        raise RuntimeError("Unexpected ping result from database")
                async with db.execute("SELECT count(*) as count FROM sqlite_master WHERE type='table'") as cursor:
                    table_count = (await cursor.fetchone())["count"]

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            return {
                "status": "connected",
                "engine": "sqlite_wal",
                "path": self.db_path,
                "latency_ms": latency_ms,
                "tables_count": table_count,
                "is_healthy": True
            }
        except Exception as e:
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            logger.error(f"Database health check failed: {e}", extra={"subsystem": "DATABASE"})
            return {
                "status": "disconnected",
                "engine": "sqlite_wal",
                "path": self.db_path,
                "latency_ms": latency_ms,
                "error": str(e),
                "is_healthy": False
            }


# Singleton database instance
db_manager = DatabaseManager()


async def get_db() -> AsyncGenerator[aiosqlite.Connection, None]:
    """FastAPI dependency for accessing database connections."""
    if not db_manager._is_initialized:
        await db_manager.initialize()
    async with aiosqlite.connect(db_manager.db_path) as connection:
        connection.row_factory = aiosqlite.Row
        yield connection
