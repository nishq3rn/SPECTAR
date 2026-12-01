"""
PROJECT SPECTAR - Voice Assistant Conversation Context Manager
Maintains multi-turn conversational history, live application state sync,
stale-context shift detection, two-phase confirmation, idempotency cache, and undo memory.
"""

import time
from collections import OrderedDict
from typing import Dict, Any, List, Optional


class ConversationTurn:
    def __init__(
        self,
        turn_id: str,
        user_utterance: str,
        detected_intent: str,
        extracted_entities: Dict[str, Any],
        assistant_response: str,
        flight_id: str = "NONE",
        current_page: str = "overview",
        timestamp: Optional[float] = None,
    ):
        self.turn_id = turn_id
        self.user_utterance = user_utterance
        self.detected_intent = detected_intent
        self.extracted_entities = extracted_entities
        self.assistant_response = assistant_response
        self.flight_id = flight_id
        self.current_page = current_page
        self.timestamp = timestamp if timestamp is not None else time.time()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "turn_id": self.turn_id,
            "user_utterance": self.user_utterance,
            "detected_intent": self.detected_intent,
            "extracted_entities": self.extracted_entities,
            "assistant_response": self.assistant_response,
            "flight_id": self.flight_id,
            "current_page": self.current_page,
            "timestamp": self.timestamp,
        }


class ConversationContextManager:
    """Manages active session context, stale-state checks, idempotency, and confirmation/undo."""

    def __init__(self, ttl_seconds: float = 300.0):
        self.active_engine_id = "FLIGHT-001"
        self.active_mission_id = "MALE_UAV_PATROL_01"
        self.current_page = "overview"
        self.last_flight_id: Optional[str] = None
        self.last_page: Optional[str] = None
        self.last_sensor_channel: Optional[str] = None
        self.last_subsystem: Optional[str] = None
        self.last_intent: Optional[str] = None
        self.pending_confirmation: Optional[Dict[str, Any]] = None
        self.last_undo_action: Optional[Dict[str, Any]] = None
        self.history: List[ConversationTurn] = []
        self.ttl_seconds = ttl_seconds
        self.last_interaction_time = time.time()

        # Idempotency & deduplication stores (bounded to 100 entries)
        self._idempotency_cache: OrderedDict[str, Dict[str, Any]] = OrderedDict()
        self._last_utterance_fingerprint: Optional[str] = None
        self._last_utterance_ts: float = 0.0
        self._last_utterance_result: Optional[Dict[str, Any]] = None
        self.cancelled_turn_ids: set[str] = set()

    def sync_live_context(self, flight_id: str, current_page: str) -> Dict[str, Any]:
        """Checks whether application context shifted since previous turn and updates tracking."""
        shift_reasons: List[str] = []
        if self.last_flight_id and flight_id and self.last_flight_id != flight_id:
            shift_reasons.append(f"active flight switched from {self.last_flight_id} to {flight_id}")
            # Clear pending confirmation bound to the prior flight so stale confirms never fire!
            if self.pending_confirmation:
                self.pending_confirmation = None
        if self.last_page and current_page and self.last_page != current_page:
            shift_reasons.append(f"view changed from '{self.last_page}' to '{current_page}'")

        self.active_engine_id = flight_id or self.active_engine_id
        self.current_page = current_page or self.current_page
        return {
            "shifted": len(shift_reasons) > 0,
            "shift_reasons": shift_reasons,
            "previous_flight_id": self.last_flight_id,
            "previous_page": self.last_page,
        }

    def check_idempotency(
        self, request_id: Optional[str], utterance: str, current_index: Optional[int] = None
    ) -> Optional[Dict[str, Any]]:
        now = time.time()
        if request_id and request_id in self._idempotency_cache:
            cached = dict(self._idempotency_cache[request_id])
            cached["deduplicated"] = True
            return cached

        fp = utterance.strip().lower()
        # Only dedupe un-keyed identical retries within 0.8s if live frame index hasn't changed
        if (
            not request_id
            and self._last_utterance_fingerprint == fp
            and (now - self._last_utterance_ts) < 0.8
            and self._last_utterance_result is not None
            and fp not in ("yes", "confirm", "no", "cancel")
            and (
                current_index is None
                or (self._last_utterance_result.get("provenance") or {}).get("sample_index") == current_index
            )
        ):
            cached = dict(self._last_utterance_result)
            cached["deduplicated"] = True
            return cached
        return None

    def store_idempotent_result(
        self, request_id: Optional[str], utterance: str, result: Dict[str, Any]
    ) -> None:
        if request_id:
            self._idempotency_cache[request_id] = dict(result)
            if len(self._idempotency_cache) > 100:
                self._idempotency_cache.popitem(last=False)
        self._last_utterance_fingerprint = utterance.strip().lower()
        self._last_utterance_ts = time.time()
        self._last_utterance_result = dict(result)

    def record_turn(
        self,
        turn_id: str,
        utterance: str,
        intent: str,
        entities: Dict[str, Any],
        response: str,
        flight_id: str = "NONE",
        current_page: str = "overview",
    ):
        self.last_interaction_time = time.time()
        turn = ConversationTurn(
            turn_id=turn_id,
            user_utterance=utterance,
            detected_intent=intent,
            extracted_entities=entities,
            assistant_response=response,
            flight_id=flight_id,
            current_page=current_page,
            timestamp=self.last_interaction_time,
        )
        self.history.append(turn)

        self.last_flight_id = flight_id or self.last_flight_id
        self.last_page = current_page or self.last_page
        self.last_intent = intent
        if "sensor_channel" in entities:
            self.last_sensor_channel = entities["sensor_channel"]
        if "subsystem" in entities:
            self.last_subsystem = entities["subsystem"]
        if "target_page" in entities:
            self.current_page = entities["target_page"]
            self.last_page = entities["target_page"]

    def set_pending_action(
        self,
        action_type: str,
        details: Dict[str, Any],
        prompt: str,
        capability_id: str = "unknown",
        bound_flight_id: Optional[str] = None,
    ):
        self.pending_confirmation = {
            "action_type": action_type,
            "capability_id": capability_id,
            "details": details,
            "prompt": prompt,
            "bound_flight_id": bound_flight_id,
            "created_at": time.time(),
            "expires_at": time.time() + 45.0,
        }

    def get_pending_action(self) -> Optional[Dict[str, Any]]:
        if not self.pending_confirmation:
            return None
        if time.time() > self.pending_confirmation["expires_at"]:
            self.pending_confirmation = None
            return None
        return self.pending_confirmation

    def clear_pending_action(self):
        self.pending_confirmation = None

    def set_undo_action(self, undo_payload: Optional[Dict[str, Any]]) -> None:
        self.last_undo_action = undo_payload

    def get_undo_action(self) -> Optional[Dict[str, Any]]:
        return self.last_undo_action

    def reset(self):
        self.history.clear()
        self.last_sensor_channel = None
        self.last_subsystem = None
        self.last_intent = None
        self.last_flight_id = None
        self.last_page = None
        self.pending_confirmation = None
        self.last_undo_action = None
        self._idempotency_cache.clear()
        self._last_utterance_fingerprint = None
        self._last_utterance_result = None
        self.last_interaction_time = time.time()


default_context_manager = ConversationContextManager()
