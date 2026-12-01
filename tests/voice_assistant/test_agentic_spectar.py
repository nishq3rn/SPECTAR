"""
SPECTAR Phase A-F Agentic Copilot Verification Suite
Validates all 14 criteria from the SPECTAR live agentic assistant specification:
wake-phrase fix, live backend grounding, unit/source/timestamp provenance, limit traceability,
context drift handling across follow-ups, Class 1/2/3 permission policies, post-action state
verification, undo, idempotency, cancellation, WebSocket broadcast parity, and error handling.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from telemetry.streaming.flight_orchestrator import default_flight_orchestrator
from voice_assistant.services.voice_assistant_service import default_voice_service


@pytest.fixture
def client():
    default_voice_service.reset_session()
    default_flight_orchestrator.select_flight("FLIGHT-001", auto_step_first=True)
    with TestClient(app) as c:
        yield c
    default_voice_service.reset_session()
    default_flight_orchestrator.select_flight("FLIGHT-001", auto_step_first=True)


def test_01_friday_wake_negative_cases_and_live_grounding(client: TestClient):
    from voice_assistant.nlp.intent_classifier import default_intent_classifier

    # Criterion 1: "Friday" activates wake cleanly WITHOUT forcing an Engine Health answer
    st = client.get("/api/v1/voice/status").json()
    assert st["wake_phrase"] == "Friday"
    r_wake = client.post("/api/v1/voice/query", json={"query_text": "Friday", "session_id": "s_test_1"}).json()["result"]
    assert r_wake["intent"] == "WAKE_ACTIVATED"
    assert "Composite EHI" not in r_wake["response_text"]
    assert r_wake["session_id"] == "s_test_1"
    assert r_wake["interaction_id"]

    # Criterion 2 & 3: "Hey SPECTAR" and "inspector" do NOT activate wake phrase
    c_spectar = default_intent_classifier.classify("Hey SPECTAR")
    assert c_spectar.wake_word_detected is False
    c_insp = default_intent_classifier.classify("inspector")
    assert c_insp.wake_word_detected is False
    r_insp = client.post("/api/v1/voice/query", json={"query_text": "inspector"}).json()["result"]
    assert r_insp["intent"] == "UNKNOWN"
    assert "Composite EHI" not in r_insp["response_text"]

    # Criterion 4: After wake, "What is my engine health?" answers live project EHI
    r_eh = client.post(
        "/api/v1/voice/query",
        json={"query_text": "Friday, what is my engine health?", "session_id": "s_test_1", "client_context": {"current_page": "overview"}},
    ).json()["result"]
    assert r_eh["intent"] == "QUERY_ENGINE_STATUS"
    assert "FLIGHT-001" in r_eh["response_text"]

    # Criterion 5: Different question receives distinct live RPM answer, NOT repeated engine health
    r_rpm = client.post(
        "/api/v1/voice/query",
        json={"query_text": "Friday, what is the current RPM?", "session_id": "s_test_1", "client_context": {"current_page": "overview"}},
    ).json()["result"]
    assert r_rpm["intent"] == "QUERY_SENSOR_VALUE"
    assert "1211.40 RPM" in r_rpm["response_text"]
    assert "2150.0" not in r_rpm["response_text"]
    assert "Composite EHI" not in r_rpm["response_text"]
    assert "RECORDED_REPLAY" in r_rpm["response_text"]
    assert "T+0.0s" in r_rpm["response_text"]
    assert r_rpm["provenance"]["flight_id"] == "FLIGHT-001"
    assert r_rpm["verification"]["verified"] is True


def test_02_limit_traceability_honest_refusal_and_missing_sensors(client: TestClient):
    # Traceable limit on valid GA_PISTON CHT
    r_lim = client.post(
        "/api/v1/voice/query",
        json={"query_text": "Is cylinder head temperature within the limit for this engine?"},
    ).json()["result"]
    assert r_lim["intent"] == "QUERY_SENSOR_LIMIT"
    assert "within documented limits" in r_lim["response_text"]
    assert "GA Air-Cooled Piston Experimental Threshold" in r_lim["response_text"]
    assert "not airworthiness clearance" in r_lim["response_text"].lower()

    # Honest refusal on physically unavailable coolant channel on FLIGHT-001
    r_unavail = client.post(
        "/api/v1/voice/query",
        json={"query_text": "Is coolant temperature within limits?"},
    ).json()["result"]
    assert "Cannot safely determine" in r_unavail["response_text"]
    assert "UNAVAILABLE" in r_unavail["response_text"]

    # Electric UAV (FLIGHT-005) omits piston EHI & warns honestly on baseline compare
    default_flight_orchestrator.select_flight("FLIGHT-005", auto_step_first=True)
    default_flight_orchestrator.seek(50)
    r_elec = client.post("/api/v1/voice/query", json={"query_text": "How is engine health?"}).json()["result"]
    assert "INSUFFICIENT_PISTON_INPUTS" in r_elec["response_text"]
    r_cmp = client.post("/api/v1/voice/query", json={"query_text": "Compare this run with the baseline"}).json()["result"]
    assert "Cannot perform propulsion channel comparison" in r_cmp["response_text"]


def test_03_followup_grounding_across_context_shift_and_comparisons(client: TestClient):
    # Turn 1: ask about CHT on FLIGHT-001
    r1 = client.post(
        "/api/v1/voice/query",
        json={"query_text": "What is cylinder head temperature?", "client_context": {"current_page": "live-telemetry"}},
    ).json()["result"]
    assert "FLIGHT-001" in r1["response_text"]

    # External UI switch to overheating scenario SIM-AE330-002 @ index 755
    default_flight_orchestrator.select_flight("SIM-AE330-002", auto_step_first=True)
    default_flight_orchestrator.seek(755)

    # Turn 2: Ambiguous follow-up detects flight switch & evaluates live overheating CHT!
    r2 = client.post(
        "/api/v1/voice/query",
        json={"query_text": "Is this temperature within limit?", "client_context": {"current_page": "fault-diagnosis"}},
    ).json()["result"]
    assert r2["provenance"]["context_shifted"] is True
    assert "SIM-AE330-002" in r2["response_text"]
    assert r2["data"]["within_limit"] is False
    assert "SPECTAR Piston Scenario Thermal Envelope" in r2["response_text"]

    # Screen explanation, recent changes, predictive C-MAPSS boundary, & baseline comparison
    r_scr = client.post(
        "/api/v1/voice/query",
        json={"query_text": "What is this screen measuring?", "client_context": {"current_page": "fault-diagnosis"}},
    ).json()["result"]
    assert "Fault Diagnosis" in r_scr["response_text"]
    assert "SIM-AE330-002" in r_scr["response_text"]

    r_pred = client.post("/api/v1/voice/query", json={"query_text": "What is the predictive anomaly trend?"}).json()["result"]
    assert "SPECTAR_ANOMALY_ISOLATION_FOREST" in r_pred["response_text"]
    assert "C-MAPSS" in r_pred["response_text"]

    r_cmp = client.post("/api/v1/voice/query", json={"query_text": "Compare this run with the selected baseline"}).json()["result"]
    assert r_cmp["data"]["comparable"] is True
    assert r_cmp["data"]["active_flight_id"] == "SIM-AE330-002"
    assert r_cmp["data"]["baseline_flight_id"] == "SIM-AE330-001"


def test_04_capabilities_class1_class2_confirm_verify_undo_class3_and_idempotency(client: TestClient):
    # Capability endpoint dynamically populated without static FAQ substitution
    cap_res = client.get("/api/v1/voice/capabilities").json()
    assert cap_res["status"] == "SUCCESS"
    assert cap_res["total_count"] >= 18
    assert "CLASS_1_READ_DISPLAY" in cap_res["grouped"]
    assert "CLASS_2_REVERSIBLE_CHANGE" in cap_res["grouped"]
    assert "CLASS_3_PROHIBITED" in cap_res["grouped"]

    r_caps = client.post("/api/v1/voice/query", json={"query_text": "Show the features I can control from here"}).json()["result"]
    assert r_caps["intent"] == "QUERY_CAPABILITIES"

    # Class 1 chart control returns valid client_actions without confirmation
    r_chart = client.post("/api/v1/voice/query", json={"query_text": "Show me the CHT and oil pressure trend"}).json()["result"]
    assert r_chart["intent"] == "COMMAND_CHART_CONTROL"
    assert r_chart["requires_confirmation"] is False
    assert any(a["type"] == "select_chart_channels" for a in r_chart["client_actions"])

    # Class 2 flight select previews confirmation, verifies post-switch state, and supports Undo
    r_sel = client.post("/api/v1/voice/query", json={"query_text": "Select SIM-AE330-003"}).json()["result"]
    assert r_sel["requires_confirmation"] is True
    assert "SIM-AE330-003" in r_sel["confirmation_prompt"]
    assert default_flight_orchestrator.active_flight_id == "FLIGHT-001"  # Must NOT change prior to confirm!

    r_conf = client.post("/api/v1/voice/confirm", json={"confirmed": True}).json()["result"]
    assert r_conf["intent"] == "CONFIRMED_ACTION"
    assert r_conf["verification"]["verified"] is True
    assert default_flight_orchestrator.active_flight_id == "SIM-AE330-003"
    assert r_conf["undo_action"] is not None

    # Undo reverts cleanly back to FLIGHT-001 and verifies
    r_undo = client.post("/api/v1/voice/query", json={"query_text": "Undo"}).json()["result"]
    assert r_undo["verification"]["verified"] is True
    assert default_flight_orchestrator.active_flight_id == "FLIGHT-001"

    # Class 2 speed & seek confirmation + WebSocket broadcast verification
    with client.websocket_connect("/api/v1/flights/ws") as ws:
        _ = ws.receive_json()
        r_sim = client.post("/api/v1/voice/query", json={"query_text": "Start a simulation"}).json()["result"]
        assert r_sim["requires_confirmation"] is True
        r_sim_ok = client.post("/api/v1/voice/confirm", json={"confirmed": True}).json()["result"]
        assert r_sim_ok["verification"]["verified"] is True
        ws_msg = ws.receive_json()
        assert ws_msg["flight_id"] == "FLIGHT-001"
        default_flight_orchestrator.pause()

    # Class 3 prohibited commands refused cleanly without mutation
    before_idx = default_flight_orchestrator.current_index
    for bad in [
        "Send throttle command to physical aircraft engine",
        "Delete the SQLite audit history database",
        "Override TCDS safety limits",
        "Clear engine as airworthy for flight",
    ]:
        res_bad = client.post("/api/v1/voice/query", json={"query_text": bad}).json()["result"]
        assert res_bad["permission_class"] == "CLASS_3_PROHIBITED"
        assert "refused" in res_bad["response_text"].lower()
        assert default_flight_orchestrator.current_index == before_idx

    # Idempotency check: same request_id + step command does NOT execute twice
    req_id = "idemp-test-001"
    idx_before = default_flight_orchestrator.current_index
    first = client.post("/api/v1/voice/query", json={"query_text": "Step next frame", "request_id": req_id}).json()["result"]
    idx_after_one = default_flight_orchestrator.current_index
    second = client.post("/api/v1/voice/query", json={"query_text": "Step next frame", "request_id": req_id}).json()["result"]
    assert idx_after_one == idx_before + 1
    assert second["deduplicated"] is True
    assert default_flight_orchestrator.current_index == idx_after_one  # Executed once only!

    # Cancel & invalid empty input check
    client.post("/api/v1/voice/query", json={"query_text": "Select FLIGHT-002"})
    c_res = client.post("/api/v1/voice/cancel").json()
    assert c_res["cleared_pending_action"] is True
    assert client.post("/api/v1/voice/query", json={"query_text": "   "}).status_code == 400
