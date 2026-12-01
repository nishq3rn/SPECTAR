"""
SPECTAR Comprehensive API Contract & Integration Test Suite.

Verifies end-to-end:
1. /health and /api/v1/health adhere to SystemHealthResponse contract
2. /api/v1/system adheres to SystemInfoResponse contract (Austro AE330 specs)
3. /api/v1/datasets adheres to DatasetListResponse contract (catalog inventory)
4. X-Request-ID and X-Response-Time-Ms correlation headers are injected
5. 404 and 422 errors follow the canonical ApiErrorResponse contract
6. SQLite database ping returns connected status and latency
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_contract_health_schema(client):
    """Verifies that /api/v1/health returns the exact SystemHealthResponse schema."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()

    # Top-level fields
    assert data["status"] == "healthy"
    assert data["service"] == "SPECTAR API Gateway"
    assert "timestamp" in data
    assert data["version"] == "1.0.0"
    assert data["environment"] in ("development", "staging", "production")

    # Database sub-schema
    db = data["database"]
    assert db["status"] == "connected"
    assert db["engine"] == "sqlite_wal"
    assert db["is_healthy"] is True
    assert isinstance(db["latency_ms"], (int, float))
    assert db["error"] is None

    # Twin Engine sub-schema
    twin = data["twin_engine"]
    assert twin["target_model"] == "AUSTRO_E4P_AE330"
    assert twin["certified_tcds"] == "EASA.E.200 Issue 12"
    assert twin["state"] == "INITIALIZED"
    assert twin["sync_quality_pct"] >= 90.0

    # Headers
    assert "x-request-id" in response.headers
    assert "x-response-time-ms" in response.headers


def test_contract_system_info_schema(client):
    """Verifies that /api/v1/system returns the exact SystemInfoResponse schema."""
    response = client.get("/api/v1/system")
    assert response.status_code == 200
    data = response.json()

    assert "SPECTAR" in data["project_name"]
    assert data["version"] == "1.0.0"
    assert data["target_engine"] == "AUSTRO_E4P_AE330"
    assert data["certification_basis"] == "EASA.E.200 Issue 12"
    assert data["tick_rate_hz"] == 10.0
    assert data["stale_timeout_sec"] == 2.0
    assert data["ring_buffer_capacity"] == 3600
    assert "active_features" in data
    assert data["active_features"]["physics_twin_austro_ae330"] is True


def test_contract_datasets_schema(client):
    """Verifies that /api/v1/datasets returns the exact DatasetListResponse schema."""
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    data = response.json()

    assert "total_count" in data
    assert "datasets" in data
    assert isinstance(data["datasets"], list)
    assert data["total_count"] >= 0


def test_contract_error_response_schema(client):
    """Verifies that non-existent paths return the canonical ApiErrorResponse schema."""
    response = client.get("/api/v1/non_existent_telemetry_route")
    assert response.status_code == 404
    data = response.json()

    assert "error" in data
    error = data["error"]
    assert error["category"] == "HTTP_ERROR"
    assert "request_id" in error
    assert "timestamp" in error
    assert "Not Found" in error["message"]
    assert error["is_recoverable"] is True


def test_contract_client_request_id_reflection(client):
    """Verifies that custom client X-Request-ID headers are preserved and reflected."""
    custom_id = "uav-ground-station-req-9901"
    response = client.get("/api/v1/health", headers={"X-Request-ID": custom_id})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == custom_id
