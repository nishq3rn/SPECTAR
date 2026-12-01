"""
SPECTAR Stage 10 End-to-End Integration & Verification Suite.
Covers catalog filtering, flight normalization, stale-state isolation across switches,
timestamp-driven stream controls, WebSocket live updates, multi-module reactivity
(Live Monitoring, Digital Twin, Engine Health, Fault Diagnosis, Predictive ML,
Mission Reliability), Historical audit persistence, Report exports (PDF/CSV/MD/JSON),
Settings live threshold propagation, hardware port ingestion, and malformed inputs.
"""

from __future__ import annotations

import copy
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from configs.runtime_config_manager import default_config_manager
from telemetry.streaming.flight_orchestrator import default_flight_orchestrator


@pytest.fixture
def client():
    orig_cfg = copy.deepcopy(default_config_manager.get_config())
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # Restore runtime configuration & leave default flight ready cleanly
        default_config_manager.update_config(
            {"thresholds": orig_cfg["thresholds"]},
            summary="Test cleanup threshold restore",
        )
        default_flight_orchestrator.select_flight("FLIGHT-001", auto_step_first=True)


def test_01_flight_catalog_classification_filtering_and_metadata(client: TestClient):
    res = client.get("/api/v1/flights")
    assert res.status_code == 200
    body = res.json()
    assert body["total_count"] == 9
    assert len(body["flights"]) == 9

    cats = {f["flight_id"]: f["category"] for f in body["flights"]}
    for real_id in ["FLIGHT-001", "FLIGHT-002", "FLIGHT-003", "FLIGHT-004", "FLIGHT-005"]:
        assert cats[real_id] == "A_ACTUAL_FLIGHT"
    for sim_id in ["SIM-AE330-001", "SIM-AE330-002", "SIM-AE330-003", "SIM-AE330-004"]:
        assert cats[sim_id] == "D_SIMULATED_REPLAY"

    # Search & filter queries
    res_sim = client.get("/api/v1/flights", params={"category": "D_SIMULATED_REPLAY"})
    assert res_sim.status_code == 200
    assert res_sim.json()["total_count"] == 4

    res_alfa = client.get("/api/v1/flights", params={"search": "ALFA"})
    assert res_alfa.status_code == 200
    assert res_alfa.json()["total_count"] == 1
    assert res_alfa.json()["flights"][0]["flight_id"] == "FLIGHT-005"

    # Metadata endpoint + 404 check
    meta_ok = client.get("/api/v1/flights/FLIGHT-001/metadata")
    assert meta_ok.status_code == 200
    meta = meta_ok.json()
    assert meta["category"] == "A_ACTUAL_FLIGHT"
    assert "unit_consistency" in meta["validation"]
    assert "channel_metadata" in meta
    assert meta["record_count"] == 3482

    meta_missing = client.get("/api/v1/flights/UNKNOWN-FLIGHT/metadata")
    assert meta_missing.status_code == 404


def test_02_stream_controls_normalization_and_stale_state_isolation(client: TestClient):
    # Ensure explicit replay disclaimer & hardware state
    init_state = client.post("/api/v1/flights/FLIGHT-001/select").json()
    assert init_state["flight_id"] == "FLIGHT-001"
    assert init_state["hardware_connected"] is False
    assert "RECORDED FLIGHT DATA" in init_state["source_banner"]
    assert init_state["stream_status"] == "READY"
    assert init_state["current_index"] == 1
    assert len(init_state["rolling_history"]) == 1

    # Check normalization & unavailable discipline on NGAFID flight
    chans = init_state["live_channels"]
    assert chans["engine_speed_rpm"]["data_origin"] == "MEASURED"
    assert chans["engine_speed_rpm"]["validity"] == "VALID"
    assert chans["engine_speed_rpm"]["unit"] == "rpm"
    assert chans["coolant_temperature_c"]["validity"] == "UNAVAILABLE"
    assert chans["coolant_temperature_c"]["value"] is None
    assert chans["manifold_pressure_bar"]["validity"] == "UNAVAILABLE"
    assert chans["manifold_pressure_bar"]["value"] is None

    # Lifecycle: start -> pause -> resume -> step -> speed -> seek -> stop -> reset
    s_start = client.post("/api/v1/flights/stream/start", json={"speed_multiplier": 5.0}).json()
    assert s_start["stream_status"] == "PLAYING"
    assert s_start["speed_multiplier"] == 5.0

    s_pause = client.post("/api/v1/flights/stream/pause").json()
    assert s_pause["stream_status"] == "PAUSED"

    s_resume = client.post("/api/v1/flights/stream/resume").json()
    assert s_resume["stream_status"] == "PLAYING"

    client.post("/api/v1/flights/stream/pause")
    s_step = client.post("/api/v1/flights/stream/step").json()
    assert s_step["current_index"] >= 2

    s_spd = client.post("/api/v1/flights/stream/speed", json={"speed_multiplier": 10.0}).json()
    assert s_spd["speed_multiplier"] == 10.0

    s_seek = client.post("/api/v1/flights/stream/seek", json={"index": 120}).json()
    assert s_seek["current_index"] == 121
    assert len(s_seek["rolling_history"]) > 10

    s_stop = client.post("/api/v1/flights/stream/stop").json()
    assert s_stop["stream_status"] == "STOPPED"

    s_reset = client.post("/api/v1/flights/stream/reset").json()
    assert s_reset["stream_status"] == "READY"
    assert s_reset["current_index"] == 1
    assert len(s_reset["rolling_history"]) == 1

    # Stale state isolation across flight switch: trigger CRITICAL fault in SIM-AE330-003 then switch back to FLIGHT-001
    client.post("/api/v1/flights/SIM-AE330-003/select")
    fault_state = client.post("/api/v1/flights/stream/seek", json={"index": 755}).json()
    assert fault_state["fault_diagnosis"]["active_fault_count"] >= 1
    assert fault_state["engine_health"]["ehi"] < 60.0

    clean_state = client.post("/api/v1/flights/FLIGHT-001/select").json()
    assert clean_state["flight_id"] == "FLIGHT-001"
    assert clean_state["current_index"] == 1
    assert len(clean_state["rolling_history"]) == 1
    assert clean_state["fault_diagnosis"]["active_fault_count"] == 0
    assert clean_state["fault_diagnosis"]["recovered_faults"] == []


def test_03_fault_scenarios_health_predictive_mission_and_insufficient_inputs(client: TestClient):
    # Test all 4 fault/scenario behaviors & real NGAFID thermal/rough flights
    client.post("/api/v1/flights/SIM-AE330-001/select")
    s_norm = client.post("/api/v1/flights/stream/seek", json={"index": 755}).json()
    assert s_norm["fault_diagnosis"]["overall_alert_state"] == "NORMAL"
    assert s_norm["engine_health"]["ehi"] >= 85.0
    assert s_norm["mission_reliability"]["mission_decision"] == "CONTINUE_MISSION"

    # SIM-AE330-002: Overheat fault detection
    client.post("/api/v1/flights/SIM-AE330-002/select")
    s_heat = client.post("/api/v1/flights/stream/seek", json={"index": 755}).json()
    heat_codes = {f["fault_code"] for f in s_heat["fault_diagnosis"]["active_faults"]}
    assert "THERMAL_OVERHEAT" in heat_codes
    assert s_heat["engine_health"]["ehi"] < 70.0

    # SIM-AE330-003: Critical low oil pressure -> escalates mission risk vs nominal
    client.post("/api/v1/flights/SIM-AE330-003/select")
    s_oil = client.post("/api/v1/flights/stream/seek", json={"index": 755}).json()
    oil_faults = {f["fault_code"]: f for f in s_oil["fault_diagnosis"]["active_faults"]}
    assert "LOW_OIL_PRESSURE" in oil_faults
    assert oil_faults["LOW_OIL_PRESSURE"]["severity"] == "CRITICAL"
    assert oil_faults["LOW_OIL_PRESSURE"]["lifecycle_state"] == "CONFIRMED"
    assert s_oil["mission_reliability"]["composite_risk_score"] > s_norm["mission_reliability"]["composite_risk_score"]
    assert s_oil["mission_reliability"]["mission_decision"] != "CONTINUE_MISSION"
    assert s_oil["mission_reliability"]["total_fuel_consumed_l"] > 0.0

    # Predictive ML + explicit C-MAPSS domain boundary
    pred = s_oil["predictive_analysis"]
    assert pred["ml_inference"]["anomaly_model"]["model_id"] == "SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0"
    assert "C-MAPSS" in pred["rul_scientific_note"]
    assert len(pred["forecast_trajectory"]) >= 1

    # SIM-AE330-004: Misfire confirmed mid-flight & recovered end-of-flight
    client.post("/api/v1/flights/SIM-AE330-004/select")
    s_mis_mid = client.post("/api/v1/flights/stream/seek", json={"index": 755}).json()
    assert "ABNORMAL_VIBRATION_MISFIRE" in {f["fault_code"] for f in s_mis_mid["fault_diagnosis"]["active_faults"]}
    total_004 = s_mis_mid["total_records"]
    s_mis_end = client.post("/api/v1/flights/stream/seek", json={"index": total_004 - 1}).json()
    assert any(f["lifecycle_state"] == "RECOVERED" for f in s_mis_end["fault_diagnosis"]["recovered_faults"])

    # Real recorded flights: FLIGHT-002, FLIGHT-003, FLIGHT-004, and ELECTRIC FLIGHT-005
    for fid in ["FLIGHT-002", "FLIGHT-003", "FLIGHT-004"]:
        client.post(f"/api/v1/flights/{fid}/select")
        mid = client.post("/api/v1/flights/stream/seek", json={"index": 500}).json()
        assert mid["digital_twin"]["model_validity"] in ("PROVISIONAL_GA_PISTON_REF", "PROVISIONAL_GA_REFERENCE", "VALID_AE330_MVEM")
        assert mid["engine_health"]["ehi"] is not None

    # FLIGHT-005 (ALFA Electric UAV): omits piston EHI & marks Digital Twin INSUFFICIENT_INPUTS cleanly
    client.post("/api/v1/flights/FLIGHT-005/select")
    f5 = client.post("/api/v1/flights/stream/seek", json={"index": 100}).json()
    assert f5["engine_health"]["ehi"] is None
    assert f5["engine_health"]["classification"] == "INSUFFICIENT_PISTON_INPUTS"
    assert f5["digital_twin"]["model_validity"] == "INSUFFICIENT_INPUTS"


def test_04_history_reports_settings_hardware_websocket_and_validation(client: TestClient):
    # Drive FLIGHT-001 and SIM-AE330-003 so history captures multiple flight sessions & faults
    client.post("/api/v1/flights/SIM-AE330-003/select")
    client.post("/api/v1/flights/stream/seek", json={"index": 755})

    hist = client.get("/api/v1/flights/history", params={"flight_id": "SIM-AE330-003"}).json()
    assert hist["count"] >= 1
    assert any(e["flight_id"] == "SIM-AE330-003" for e in hist["events"])

    # 15-section Report + Export formats (JSON, Markdown, CSV, binary PDF)
    rep_res = client.get("/api/v1/flights/SIM-AE330-003/report")
    assert rep_res.status_code == 200
    rep = rep_res.json()
    for sec in [
        "1_flight_identification",
        "2_dataset_provenance",
        "3_flight_duration",
        "6_engine_health_index",
        "8_digital_twin_comparisons",
        "9_fault_diagnosis_events",
        "11_mission_reliability_assessment",
        "14_data_quality_limitations",
        "15_recommendations",
    ]:
        assert sec in rep
    assert len(rep["9_fault_diagnosis_events"]) >= 1

    pdf_res = client.get("/api/v1/flights/SIM-AE330-003/report/export", params={"format": "pdf"})
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    csv_res = client.get("/api/v1/flights/SIM-AE330-003/report/export", params={"format": "csv"})
    assert csv_res.status_code == 200
    assert b"timestamp_sec" in csv_res.content[:400]

    md_res = client.get("/api/v1/flights/SIM-AE330-003/report/export", params={"format": "markdown"})
    assert md_res.status_code == 200
    assert b"SIM-AE330-003" in md_res.content

    json_res = client.get("/api/v1/flights/SIM-AE330-003/report/export", params={"format": "json"})
    assert json_res.status_code == 200
    assert "9_fault_diagnosis_events" in json_res.json()

    # Settings threshold propagation test: seek SIM-AE330-001 to cruise (CHT ~160 C), lower warn threshold to 100 C
    client.post("/api/v1/flights/SIM-AE330-001/select")
    client.post("/api/v1/flights/stream/seek", json={"index": 300})
    cfg = client.get("/api/v1/settings/configuration").json()["configuration"]
    new_thresh = copy.deepcopy(cfg["thresholds"])
    new_thresh["cylinder_head_temperature_c"]["PISTON_SCENARIO"]["warn_high"] = 100.0
    upd = client.put(
        "/api/v1/settings/configuration",
        json={"updates": {"thresholds": new_thresh}, "summary": "E2E threshold test"},
    )
    assert upd.status_code == 200
    state_after = client.get("/api/v1/flights/state").json()
    assert state_after["live_channels"]["cylinder_head_temperature_c"]["bounds"]["warn_high"] == 100.0
    assert state_after["live_channels"]["cylinder_head_temperature_c"]["threshold_status"] in ("WARNING", "CRITICAL")

    # Hardware ingestion adapter parity test
    hw_res = client.post(
        "/api/v1/flights/hardware/ingest",
        json={
            "timestamp_sec": 12.5,
            "engine_id": "BENCH_HW_01",
            "payload": {
                "engine_speed_rpm": 2350.0,
                "cylinder_head_temperature_c": 141.2,
                "exhaust_gas_temperature_c": 692.0,
                "oil_temperature_c": 88.5,
                "oil_pressure_bar": 4.6,
                "fuel_flow_lph": 24.5,
            },
        },
    )
    assert hw_res.status_code == 200
    hw_state = hw_res.json()
    assert hw_state["hardware_connected"] is True
    assert "PHYSICAL HARDWARE TELEMETRY" in hw_state["source_banner"]
    assert hw_state["live_channels"]["engine_speed_rpm"]["value"] == 2350.0

    # WebSocket live broadcast check
    client.post("/api/v1/flights/FLIGHT-001/select")
    with client.websocket_connect("/api/v1/flights/ws") as ws:
        initial_ws = ws.receive_json()
        assert initial_ws["flight_id"] == "FLIGHT-001"
        step_http = client.post("/api/v1/flights/stream/step").json()
        pushed_ws = ws.receive_json()
        assert pushed_ws["current_index"] == step_http["current_index"]

    # Invalid / malformed inputs cleanly rejected (404 / 422)
    assert client.post("/api/v1/flights/INVALID_ID/select").status_code == 404
    assert client.post("/api/v1/flights/stream/speed", json={"speed_multiplier": -5.0}).status_code == 422
    assert client.post("/api/v1/flights/stream/seek", json={"index": -1}).status_code == 422
    assert client.get("/api/v1/flights/FLIGHT-001/report/export", params={"format": "xlsx"}).status_code == 422
