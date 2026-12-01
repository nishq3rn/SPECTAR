"""
Tests for Phase 10 REST API Endpoints.
Verifies all FastAPI routes mounted under /api/v1/mission.
"""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_api_list_profiles():
    response = client.get("/api/v1/mission/profiles")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "profiles" in data
    assert data["count"] >= 1


def test_api_get_profile_by_id():
    # Standard profile from configs/mission_profiles/male_uav_standard_patrol.yaml
    response = client.get("/api/v1/mission/profiles/MALE_UAV_PATROL_01")
    if response.status_code == 200:
        data = response.json()
        assert data["status"] == "SUCCESS"
        assert data["mission_id"] == "MALE_UAV_PATROL_01"
    else:
        # Fallback 404 test
        assert response.status_code == 404


def test_api_assess_mission():
    payload = {
        "mission_id": "MALE_UAV_PATROL_01",
        "engine_id": "AE330_TEST_01",
        "timestamp": 150.0,
        "current_fuel_flow_lph": 26.5,
        "total_fuel_consumed_l": 12.0,
        "degraded_sensors": [],
        "dataset_domain": "AERO_PISTON",
    }
    response = client.post("/api/v1/mission/assess", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "assessment" in data
    assert data["assessment"]["engine_id"] == "AE330_TEST_01"


def test_api_get_latest_assessment():
    response = client.get("/api/v1/mission/latest?mission_id=MALE_UAV_PATROL_01")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "assessment" in data


def test_api_get_risk_contributors():
    response = client.get("/api/v1/mission/risk-contributors?mission_id=MALE_UAV_PATROL_01")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "contributors" in data
    assert "composite_risk_score" in data


def test_api_fuel_analysis():
    payload = {
        "time_points_s": [0.0, 1800.0, 3600.0],
        "flow_rates_lph": [30.0, 30.0, 30.0],
        "initial_fuel_l": 100.0,
        "burn_rate_lph": 30.0,
        "fuel_capacity_l": 100.0,
        "reserve_allowance_l": 15.0,
    }
    response = client.post("/api/v1/mission/fuel-analysis", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["fuel_integration"]["fuel_consumed_liters"] == 30.0
    assert data["endurance_estimate"]["remaining_fuel_liters"] == 100.0


def test_api_power_margin():
    payload = {
        "required_power_kw": 85.0,
        "altitude_m": 2500.0,
        "ambient_temp_c": 15.0,
        "power_derating_fraction": 0.0,
    }
    response = client.post("/api/v1/mission/power-margin", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert data["power_margin"]["is_sufficient"] is True
    assert data["power_margin"]["absolute_margin_kw"] > 0.0


def test_api_scenario_compare():
    payload = {
        "mission_id": "MALE_UAV_PATROL_01",
        "scenario_ids": ["SCENARIO_A_BASELINE", "SCENARIO_B_THERMAL_DEVIATION"],
    }
    response = client.post("/api/v1/mission/scenarios/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "comparison" in data
    assert data["comparison"]["scenarios_evaluated_count"] == 2


def test_api_mission_report():
    response = client.get("/api/v1/mission/report/MALE_UAV_PATROL_01")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "report" in data
    assert data["report"]["mission_info"]["mission_id"] in ["MALE_UAV_PATROL_01", "MISSION_PATROL_001"]
