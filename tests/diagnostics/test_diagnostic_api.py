"""
Tests for Phase 9 Diagnostic FastAPI REST Endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_get_fault_taxonomy():
    response = client.get("/api/v1/diagnostics/taxonomy")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["total_fault_modes"] >= 10
    fault_codes = [f["code"] for f in data["taxonomy"]]
    assert "FAULT_OIL_PRESS_LOSS" in fault_codes
    assert "FAULT_RAD_FOULING" in fault_codes


def test_evaluate_and_get_latest_diagnostics():
    payload = {
        "engine_id": "AE330_API_TEST",
        "timestamp": 200.0,
        "domain": "AERO_PISTON",
        "observed_values": {
            "coolant_temperature_c": 98.0,
            "oil_pressure_bar": 2.50,
            "engine_speed_rpm": 2400.0,
        },
    }
    eval_resp = client.post("/api/v1/diagnostics/evaluate", json=payload)
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["status"] == "SUCCESS"
    assert "health_assessment" in eval_data
    assert eval_data["health_assessment"]["health_index"] > 50.0

    # Query latest
    latest_resp = client.get("/api/v1/diagnostics/latest?engine_id=AE330_API_TEST")
    assert latest_resp.status_code == 200
    latest_data = latest_resp.json()
    assert latest_data["status"] == "SUCCESS"
    assert latest_data["engine_id"] == "AE330_API_TEST"


def test_explain_diagnostic_endpoint():
    # Evaluate a baseline first
    payload = {
        "engine_id": "AE330_EXPLAIN_TEST",
        "timestamp": 250.0,
        "domain": "AERO_PISTON",
        "observed_values": {"coolant_temperature_c": 82.0},
    }
    client.post("/api/v1/diagnostics/evaluate", json=payload)

    resp = client.get("/api/v1/diagnostics/explain/AE330_EXPLAIN_TEST")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "SUCCESS"
    assert "explanation" in data
    assert "narrative" in data["explanation"]
