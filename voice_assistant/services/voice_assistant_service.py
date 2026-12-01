"""
PROJECT SPECTAR - Voice Assistant Master Service
Unified entrypoint for natural-language queries, live capability introspection,
cancellation/undo, and status reporting.
"""

from typing import Dict, Any, List, Optional

from voice_assistant.capabilities.registry import default_capability_registry
from voice_assistant.context.conversation_manager import default_context_manager, ConversationContextManager
from voice_assistant.context.project_context import default_project_context
from voice_assistant.nlp.intent_classifier import default_intent_classifier
from voice_assistant.routing.request_router import default_request_router, RequestRouter


class VoiceAssistantService:
    def __init__(
        self,
        router: RequestRouter = default_request_router,
        context_mgr: ConversationContextManager = default_context_manager,
    ):
        self.router = router
        self.context_mgr = context_mgr

    def process_utterance(
        self,
        text: str,
        client_context: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.router.process_query(
            user_text=text,
            client_context=client_context,
            request_id=request_id,
            session_id=session_id,
        )

    def get_capabilities(self, grouped: bool = True) -> Dict[str, Any]:
        default_project_context.capture_observation()
        return {
            "total_count": len(default_capability_registry.list_all()),
            "grouped": default_capability_registry.list_grouped() if grouped else None,
            "capabilities": default_capability_registry.list_all(),
        }

    def cancel_pending(self) -> Dict[str, Any]:
        had_pending = self.context_mgr.get_pending_action() is not None
        self.context_mgr.clear_pending_action()
        return {
            "status": "CANCELLED",
            "cleared_pending_action": had_pending,
            "message": "Active assistant task or pending confirmation cleared cleanly.",
        }

    def get_conversation_history(self) -> List[Dict[str, Any]]:
        return [t.to_dict() for t in self.context_mgr.history]

    def reset_session(self):
        self.context_mgr.reset()

    def get_status(self) -> Dict[str, Any]:
        obs = default_project_context.capture_observation({"current_page": self.context_mgr.current_page})
        pending = self.context_mgr.get_pending_action()
        return {
            "status": "ONLINE",
            "assistant_name": "SPECTAR",
            "wake_phrase": default_intent_classifier.wake_phrase,
            "wake_phrases": [default_intent_classifier.wake_phrase],
            "turns_count": len(self.context_mgr.history),
            "active_engine_id": obs["flight_id"],
            "operating_mode": obs["operating_mode"],
            "stream_status": obs["stream_status"],
            "hardware_connected": obs["hardware_connected"],
            "has_pending_confirmation": pending is not None,
            "has_undo_available": self.context_mgr.get_undo_action() is not None,
            "current_page": self.context_mgr.current_page,
            "capabilities_count": len(default_capability_registry.list_all()),
        }


default_voice_service = VoiceAssistantService()
