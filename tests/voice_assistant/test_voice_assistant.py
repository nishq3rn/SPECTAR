"""
PROJECT SPECTAR - Voice Assistant Unit & Integration Tests
Validates intent classification, entity extraction, context memory,
two-phase command confirmation, tool execution, and REST API endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from voice_assistant.nlp.intent_classifier import default_intent_classifier, IntentCategory
from voice_assistant.nlp.entity_extractor import default_entity_extractor
from voice_assistant.context.conversation_manager import ConversationContextManager
from voice_assistant.tools.tool_registry import ToolRegistry
from voice_assistant.routing.request_router import RequestRouter
from voice_assistant.services.voice_assistant_service import VoiceAssistantService


@pytest.fixture
def test_context_mgr():
    return ConversationContextManager(ttl_seconds=60.0)


@pytest.fixture
def voice_service(test_context_mgr):
    router = RequestRouter(context_mgr=test_context_mgr, tool_reg=ToolRegistry())
    return VoiceAssistantService(router=router, context_mgr=test_context_mgr)


@pytest.fixture
def client():
    return TestClient(app)


# ============================================================================
# 1. NLP INTENT CLASSIFICATION & WAKE-WORD TESTS
# ============================================================================

def test_wake_word_and_rpm_query():
    res = default_intent_classifier.classify("Friday, what is the current RPM?")
    assert res.wake_word_detected is True
    assert res.intent == IntentCategory.QUERY_SENSOR_VALUE
    assert res.confidence >= 0.85


def test_intent_engine_status():
    res = default_intent_classifier.classify("What is the current engine status?")
    assert res.intent == IntentCategory.QUERY_ENGINE_STATUS


def test_intent_digital_twin_residuals():
    res = default_intent_classifier.classify("Show me the digital twin residuals.")
    assert res.intent == IntentCategory.QUERY_DIGITAL_TWIN


def test_intent_fault_diagnosis():
    res = default_intent_classifier.classify("Has any anomaly been detected?")
    assert res.intent == IntentCategory.QUERY_FAULT_DIAGNOSIS


def test_intent_mission_risk():
    res = default_intent_classifier.classify("What is the mission assessment and risk?")
    assert res.intent == IntentCategory.QUERY_MISSION_RISK


def test_intent_navigation_command():
    res = default_intent_classifier.classify("Open live monitoring page")
    assert res.intent == IntentCategory.COMMAND_NAVIGATION


def test_intent_replay_control_consequential():
    res = default_intent_classifier.classify("Friday, start replay")
    assert res.intent == IntentCategory.COMMAND_REPLAY_CONTROL


# ============================================================================
# 2. ENTITY EXTRACTION TESTS
# ============================================================================

def test_entity_extraction_sensors():
    e1 = default_entity_extractor.extract("Check the exhaust gas temperature")
    assert e1.get("sensor_channel") == "exhaust_gas_temperature_c"

    e2 = default_entity_extractor.extract("What is the manifold pressure?")
    assert e2.get("sensor_channel") == "manifold_pressure_bar"

    e3 = default_entity_extractor.extract("Tell me the oil pressure")
    assert e3.get("sensor_channel") == "oil_pressure_bar"


def test_entity_extraction_navigation():
    e = default_entity_extractor.extract("Navigate to fault diagnosis")
    assert e.get("target_page") == "fault-diagnosis"


def test_entity_extraction_replay():
    e = default_entity_extractor.extract("Please stop replay now")
    assert e.get("replay_action") == "stop"


# ============================================================================
# 3. CONVERSATIONAL CONTEXT & FOLLOW-UP MEMORY
# ============================================================================

def test_context_multi_turn_followup(voice_service):
    # Turn 1: Ask about RPM
    r1 = voice_service.process_utterance("What is the current RPM?")
    assert "RPM" in r1["response_text"]
    assert voice_service.context_mgr.last_sensor_channel == "engine_speed_rpm"

    # Turn 2: Follow-up without repeating context
    r2 = voice_service.process_utterance("And what about the oil pressure?")
    assert "oil pressure" in r2["response_text"].lower()
    assert voice_service.context_mgr.last_sensor_channel == "oil_pressure_bar"


# ============================================================================
# 4. TWO-PHASE COMMAND CONFIRMATION (CONSEQUENTIAL SAFETY)
# ============================================================================

def test_consequential_command_requires_confirmation(voice_service):
    # Step 1: User asks to start replay
    r1 = voice_service.process_utterance("Friday, start replay")
    assert r1["requires_confirmation"] is True
    assert "Confirm:" in r1["response_text"]
    assert voice_service.context_mgr.get_pending_action() is not None

    # Step 2: User confirms with affirmative
    r2 = voice_service.process_utterance("Yes, proceed")
    assert r2["intent"] == "CONFIRMED_ACTION"
    assert "Confirmed" in r2["response_text"]
    assert voice_service.context_mgr.get_pending_action() is None


def test_consequential_command_cancellation(voice_service):
    # Step 1: Request replay start
    voice_service.process_utterance("Start replay")
    assert voice_service.context_mgr.get_pending_action() is not None

    # Step 2: User says no / cancel
    r2 = voice_service.process_utterance("Cancel")
    assert r2["intent"] == "CANCELLED_ACTION"
    assert "cancelled" in r2["response_text"].lower()
    assert voice_service.context_mgr.get_pending_action() is None


# ============================================================================
# 5. FASTAPI REST API CONTRACTS
# ============================================================================

def test_api_voice_status(client):
    res = client.get("/api/v1/voice/status")
    assert res.status_code == 200
    data = res.json()
    assert data["assistant_name"] == "SPECTAR"
    assert data["wake_phrase"] == "Friday"
    assert data["status"] == "ONLINE"


def test_api_voice_query_sensor(client):
    payload = {"query_text": "What is the oil pressure?"}
    res = client.post("/api/v1/voice/query", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SUCCESS"
    assert "oil pressure" in body["result"]["response_text"].lower()


def test_api_voice_navigation_query(client):
    payload = {"query_text": "Open digital twin"}
    res = client.post("/api/v1/voice/query", json=payload)
    assert res.status_code == 200
    body = res.json()
    result = body["result"]
    assert result["action"]["type"] == "navigate"
    assert result["action"]["target_page"] == "digital-twin"


def test_api_voice_confirm_action(client):
    # Prime with a replay start command
    client.post("/api/v1/voice/query", json={"query_text": "start replay"})
    # Confirm
    res = client.post("/api/v1/voice/confirm", json={"confirmed": True})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SUCCESS"
    assert "Confirmed" in body["result"]["response_text"]


def test_api_voice_sensor_quality_query(client):
    res = client.post("/api/v1/voice/query", json={"query_text": "Are any sensors unavailable?"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SUCCESS"
    assert body["result"]["intent"] == "QUERY_SENSOR_QUALITY"


def test_api_voice_mission_risk_query(client):
    res = client.post("/api/v1/voice/query", json={"query_text": "What are the main mission-risk contributors?"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "SUCCESS"
    assert body["result"]["intent"] == "QUERY_MISSION_RISK"


def test_api_voice_reset(client):
    res = client.post("/api/v1/voice/reset")
    assert res.status_code == 200
    assert res.json()["status"] == "SUCCESS"
