"""
PROJECT SPECTAR - Agentic Voice & Co-Pilot REST Endpoints (v1)
Exposes context-aware natural-language queries, capability discovery, two-phase confirmation,
task cancellation, WebSocket sync triggers on Class 2 actions, and session management.
"""

from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from telemetry.streaming.flight_orchestrator import default_flight_orchestrator
from voice_assistant.services.voice_assistant_service import default_voice_service

router = APIRouter(prefix="/voice", tags=["voice"])


class ClientAppContext(BaseModel):
    current_page: Optional[str] = Field("overview", description="Active frontend view ID")
    flight_id: Optional[str] = Field(None, description="Client-observed flight ID")
    selected_chart_channels: Optional[list[str]] = Field(None, description="Currently plotted chart channels")


class VoiceQueryRequest(BaseModel):
    query_text: str = Field(..., description="Spoken or typed natural language query from user")
    session_id: Optional[str] = Field(None, description="Optional client session identifier")
    request_id: Optional[str] = Field(None, description="Idempotency token preventing duplicate execution")
    client_context: Optional[ClientAppContext] = Field(None, description="Current UI page & display context")


class VoiceConfirmRequest(BaseModel):
    confirmed: bool = Field(..., description="True to confirm pending action, False to cancel")
    session_id: Optional[str] = Field(None, description="Optional client session identifier")
    request_id: Optional[str] = Field(None, description="Idempotency token preventing duplicate confirm execution")
    client_context: Optional[ClientAppContext] = Field(None, description="Current UI page context")


async def _sync_ws_if_mutated(result: Dict[str, Any]) -> None:
    """Broadcast updated telemetry frame over WebSocket when assistant executes a Class 2 backend mutation."""
    actions = result.get("client_actions") or []
    intent = result.get("intent")
    if intent in ("CONFIRMED_ACTION", "COMMAND_UNDO") or any(
        a.get("type") in ("sync_flight_state", "select_flight") for a in actions
    ):
        await default_flight_orchestrator._broadcast_state()


@router.post("/query")
async def process_voice_query(req: VoiceQueryRequest):
    """Processes a natural language request through SPECTAR's observe-plan-act-verify agent."""
    if not req.query_text.strip():
        raise HTTPException(status_code=400, detail="Query text cannot be empty.")

    ctx_dict = req.client_context.model_dump() if req.client_context else None
    res = default_voice_service.process_utterance(
        req.query_text,
        client_context=ctx_dict,
        request_id=req.request_id,
        session_id=req.session_id,
    )
    await _sync_ws_if_mutated(res)
    return {
        "status": "SUCCESS",
        "result": res,
    }


@router.post("/confirm")
async def confirm_voice_action(req: VoiceConfirmRequest):
    """Confirms or cancels a pending Class 2 command and verifies post-action state."""
    text = "yes" if req.confirmed else "cancel"
    ctx_dict = req.client_context.model_dump() if req.client_context else None
    res = default_voice_service.process_utterance(
        text,
        client_context=ctx_dict,
        request_id=req.request_id,
        session_id=req.session_id,
    )
    await _sync_ws_if_mutated(res)
    return {
        "status": "SUCCESS",
        "result": res,
    }


@router.post("/cancel")
async def cancel_voice_action():
    """Interrupts and clears any pending confirmation or active assistant state cleanly."""
    return default_voice_service.cancel_pending()


@router.get("/capabilities")
async def list_voice_capabilities():
    """Returns live dynamically refreshed capability inventory and permission classifications."""
    return {
        "status": "SUCCESS",
        **default_voice_service.get_capabilities(grouped=True),
    }


@router.get("/status")
async def get_voice_status():
    """Returns current voice assistant readiness, active flight/mode, and wake-phrase metadata."""
    return default_voice_service.get_status()


@router.get("/history")
async def get_voice_history():
    """Returns conversational history for the active session."""
    return {
        "turns": default_voice_service.get_conversation_history(),
    }


@router.post("/reset")
async def reset_voice_session():
    """Clears conversational context, undo state, and pending confirmations."""
    default_voice_service.reset_session()
    return {"status": "SUCCESS", "message": "Voice session context cleared."}
