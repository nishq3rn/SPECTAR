"""
PROJECT SPECTAR - Voice Assistant Request Router
Routes natural language queries through the bounded Observe-Plan-Authorize-Act-Verify AgentOrchestrator
while maintaining full compatibility with existing RequestRouter injection patterns.
"""

from typing import Dict, Any, Optional

from voice_assistant.agent.orchestrator import AgentOrchestrator
from voice_assistant.context.conversation_manager import default_context_manager
from voice_assistant.tools.tool_registry import default_tool_registry


class RequestRouter:
    """Thin compatibility facade delegating directly to AgentOrchestrator."""

    def __init__(self, context_mgr=default_context_manager, tool_reg=default_tool_registry):
        self.context_mgr = context_mgr
        self.tool_reg = tool_reg
        self.agent = AgentOrchestrator(context_mgr=context_mgr, tool_reg=tool_reg)

    def process_query(
        self,
        user_text: str,
        client_context: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.agent.process_query(
            user_text=user_text,
            client_context=client_context,
            request_id=request_id,
            session_id=session_id,
        )


default_request_router = RequestRouter()
