"""
Project SPECTAR - Backend Health Endpoint Tests
================================================
Validates health check responses, database connectivity, and twin state contracts.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_health_returns_200_and_valid_schema(client: TestClient):
    """Verifies that GET /health returns 200 with complete system health payload."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "SPECTAR API Gateway"
    assert "version" in data
    assert "environment" in data
    assert "timestamp" in data

    # Verify database health block
    db_health = data["database"]
    assert db_health["status"] == "connected"
    assert db_health["engine"] == "sqlite_wal"
    assert db_health["is_healthy"] is True
    assert db_health["tables_count"] >= 6
    assert isinstance(db_health["latency_ms"], (int, float))

    # Verify digital twin state block
    twin = data["twin_engine"]
    assert twin["target_model"] == "AUSTRO_E4P_AE330"
    assert twin["certified_tcds"] == "EASA.E.200 Issue 12"
    assert twin["state"] == "INITIALIZED"
    assert twin["sync_quality_pct"] >= 95.0

    # Verify subsystem map
    assert data["subsystems"]["database_sqlite"] == "OK"
    assert data["subsystems"]["physics_twin"] == "READY"


def test_api_v1_health_matches_root_health(client: TestClient):
    """Verifies that /api/v1/health and /health return consistent schemas."""
    r_root = client.get("/health")
    r_v1 = client.get("/api/v1/health")

    assert r_root.status_code == 200
    assert r_v1.status_code == 200
    assert r_root.json()["status"] == r_v1.json()["status"]
    assert r_root.json()["twin_engine"] == r_v1.json()["twin_engine"]
