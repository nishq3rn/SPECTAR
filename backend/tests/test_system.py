"""
Project SPECTAR - System Specification Endpoint Tests
======================================================
Validates runtime manifests, target engine specifications, and active features.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_system_info_returns_austro_ae330_spec(client: TestClient):
    """Verifies that GET /api/v1/system correctly reports Austro AE330 specifications."""
    response = client.get("/api/v1/system")
    assert response.status_code == 200
    data = response.json()

    assert data["target_engine"] == "AUSTRO_E4P_AE330"
    assert data["certification_basis"] == "EASA.E.200 Issue 12"
    assert data["tick_rate_hz"] == 10.0
    assert data["stale_timeout_sec"] == 2.0
    assert data["ring_buffer_capacity"] == 3600
    assert data["active_features"]["physics_twin_austro_ae330"] is True
    assert data["active_features"]["database_persistence"] is True


def test_datasets_endpoint_returns_catalog(client: TestClient):
    """Verifies that GET /api/v1/datasets returns valid dataset collection."""
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    data = response.json()
    assert "total_count" in data
    assert isinstance(data["datasets"], list)
