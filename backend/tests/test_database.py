"""
Project SPECTAR - Database Unit Tests
======================================
Tests database initialization, health probing, and resilience under failure.
"""

import pytest
import os
import tempfile
from backend.app.database.connection import DatabaseManager


@pytest.mark.asyncio
async def test_database_manager_in_memory_or_temp_initialization():
    """Verifies that DatabaseManager initializes all tables in an isolated temp database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        temp_db_path = tmp.name

    try:
        manager = DatabaseManager(db_path=temp_db_path)
        await manager.initialize()

        health = await manager.check_health()
        assert health["status"] == "connected"
        assert health["is_healthy"] is True
        assert health["tables_count"] >= 6
    finally:
        if os.path.exists(temp_db_path):
            os.remove(temp_db_path)


@pytest.mark.asyncio
async def test_database_manager_reports_failure_on_invalid_path():
    """Verifies that DatabaseManager accurately reports disconnected state on unwritable paths."""
    # Attempt connecting to an illegal directory path
    illegal_path = "/non_existent_system_dir_spectar/illegal.db"
    manager = DatabaseManager(db_path=illegal_path)

    health = await manager.check_health()
    assert health["status"] == "disconnected"
    assert health["is_healthy"] is False
    assert "error" in health
