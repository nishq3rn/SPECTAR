"""
PROJECT SPECTAR — Bounded Observe-Interpret-Plan-Authorize-Act-Verify Agent (Phase B & D)
Grounds every answer and command in live ProjectContextService + CapabilityRegistry,
enforces Class 1/2/3 safety boundaries, performs post-action verification, supports undo,
and preserves request-level idempotency across retries and repeated speech events.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from voice_assistant.capabilities.registry import PermissionClass, default_capability_registry
from voice_assistant.context.conversation_manager import ConversationContextManager, default_context_manager
from voice_assistant.context.project_context import ProjectContextService, SCREEN_CATALOG, default_project_context
from voice_assistant.nlp.entity_extractor import EntityExtractor, default_entity_extractor
from voice_assistant.nlp.intent_classifier import IntentCategory, IntentClassifier, default_intent_classifier
from voice_assistant.responses.response_generator import ResponseGenerator, default_response_generator
from voice_assistant.tools.tool_registry import ToolRegistry, default_tool_registry

try:
    from backend.app.core.logging import logger as _spectar_logger
except Exception:
    _spectar_logger = logging.getLogger("spectar.voice")


THERMAL_CHANNELS = {
    "cylinder_head_temperature_c",
    "cht_1_c",
    "cht_2_c",
    "cht_3_c",
    "cht_4_c",
    "exhaust_gas_temperature_c",
    "egt_1_c",
    "egt_2_c",
    "egt_3_c",
    "egt_4_c",
    "oil_temperature_c",
    "coolant_temperature_c",
    "ambient_temperature_c",
}


class AgentOrchestrator:
    """Central observe-plan-authorize-act-verify orchestrator for SPECTAR."""

    def __init__(
        self,
        context_mgr: ConversationContextManager = default_context_manager,
        tool_reg: ToolRegistry = default_tool_registry,
        project_ctx: ProjectContextService = default_project_context,
        cap_reg=default_capability_registry,
        intent_clf: IntentClassifier = default_intent_classifier,
        entity_ext: EntityExtractor = default_entity_extractor,
        resp_gen: ResponseGenerator = default_response_generator,
    ) -> None:
        self.context_mgr = context_mgr
        self.tool_reg = tool_reg
        self.project_ctx = project_ctx
        self.cap_reg = cap_reg
        self.intent_clf = intent_clf
        self.entity_ext = entity_ext
        self.resp_gen = resp_gen

    @staticmethod
    def _utc_now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _make_provenance(obs: Dict[str, Any], shift_info: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "flight_id": obs["flight_id"],
            "operating_mode": obs["operating_mode"],
            "stream_status": obs["stream_status"],
            "timestamp_sec": obs["current_timestamp_sec"],
            "sample_index": obs["current_index"],
            "total_records": obs["total_records"],
            "speed_multiplier": obs["speed_multiplier"],
            "hardware_connected": obs["hardware_connected"],
            "engine_profile": obs["engine_profile"],
            "engine_or_aircraft": obs["engine_or_aircraft"],
            "source_banner": obs["source_banner"],
            "current_page": obs["client_context"]["current_page"],
            "context_shifted": shift_info.get("shifted", False),
            "shift_reasons": shift_info.get("shift_reasons", []),
        }

    def _execute_verified_class2_action(
        self, action_type: str, details: Dict[str, Any], obs_before: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Executes a Class 2 backend change and immediately reads back live state to verify."""
        undo_action: Optional[Dict[str, Any]] = None
        client_actions: List[Dict[str, Any]] = [{"type": "sync_flight_state"}]
        citations: List[str] = []
        evidence: List[Dict[str, Any]] = []

        if action_type == "REPLAY_CONTROL":
            act = details.get("action", "start")
            spd = details.get("speed_multiplier")
            seek_idx = details.get("seek_index")
            prev_status = obs_before["stream_status"]
            prev_speed = obs_before["speed_multiplier"]
            prev_index = max(0, int(obs_before["current_index"]) - 1)

            res = self.tool_reg.execute_replay_action(act, speed_multiplier=spd, seek_index=seek_idx)
            # Step 6: Verify state via fresh readback
            obs_after = self.project_ctx.capture_observation(obs_before.get("client_context"))
            actual_status = obs_after["stream_status"]
            actual_idx = obs_after["current_index"]
            actual_speed = obs_after["speed_multiplier"]

            verified = bool(res.get("verified", False))
            if act == "start":
                verified = verified and actual_status in ("PLAYING", "COMPLETED")
                undo_action = {"label": "Pause Stream", "action_type": "REPLAY_CONTROL", "details": {"action": "pause"}}
            elif act == "pause":
                verified = verified and actual_status == "PAUSED"
                undo_action = {"label": "Resume Stream", "action_type": "REPLAY_CONTROL", "details": {"action": "resume"}}
            elif act == "stop":
                verified = verified and actual_status == "STOPPED"
            elif act == "reset":
                verified = verified and actual_idx == 1 and actual_status == "READY"
            elif act == "speed":
                verified = verified and abs(float(actual_speed) - float(spd or actual_speed)) < 0.01
                undo_action = {"label": f"Restore {prev_speed}x Speed", "action_type": "REPLAY_CONTROL", "details": {"action": "speed", "speed_multiplier": prev_speed}}
            elif act == "seek":
                undo_action = {"label": f"Seek Back to #{prev_index + 1}", "action_type": "REPLAY_CONTROL", "details": {"action": "seek", "seek_index": prev_index}}
            elif act == "step":
                verified = verified and actual_idx >= obs_before["current_index"]

            if not verified:
                return {
                    "verified": False,
                    "response_text": f"Replay command '{act}' executed but post-action verification did not match expected state (current status: {actual_status}, index: {actual_idx}).",
                    "action": {"type": "replay_control", "action": act, "result": res},
                    "data": obs_after,
                    "undo_action": undo_action,
                    "client_actions": client_actions,
                    "evidence": evidence,
                    "citations": ["/api/v1/flights/state"],
                }

            resp_text = (
                f"Confirmed. Verified telemetry stream '{act}' on {obs_after['flight_id']}: "
                f"status is now {actual_status} at frame #{actual_idx}/{obs_after['total_records']} "
                f"(T+{obs_after['current_timestamp_sec']:.1f}s, {actual_speed}x)."
            )
            evidence.append({
                "label": "Stream State Verified",
                "value": f"{actual_status} @ #{actual_idx} ({actual_speed}x)",
                "unit": "",
                "origin": obs_after["operating_mode"],
                "validity": "VERIFIED",
                "source": "FlightStreamOrchestrator",
                "timestamp": f"T+{obs_after['current_timestamp_sec']:.1f}s",
            })
            citations.append("/api/v1/flights/state")
            return {
                "verified": True,
                "response_text": resp_text,
                "action": {"type": "replay_control", "action": act, "result": res},
                "data": res,
                "undo_action": undo_action,
                "client_actions": client_actions,
                "evidence": evidence,
                "citations": citations,
            }

        if action_type == "FLIGHT_SELECT":
            target_fid = details["flight_id"]
            prev_fid = obs_before["flight_id"]
            res = self.tool_reg.select_flight(target_fid)
            obs_after = self.project_ctx.capture_observation(obs_before.get("client_context"))
            verified = obs_after["flight_id"] == target_fid and obs_after["current_index"] == 1
            if not verified:
                return {
                    "verified": False,
                    "response_text": f"Flight switch to {target_fid} failed state verification (active flight remains {obs_after['flight_id']}).",
                    "action": {"type": "replay_control", "action": "select_flight", "result": res},
                    "data": res,
                    "undo_action": None,
                    "client_actions": client_actions,
                    "evidence": [],
                    "citations": ["/api/v1/flights/state"],
                }

            if prev_fid and prev_fid != target_fid:
                undo_action = {"label": f"Switch Back to {prev_fid}", "action_type": "FLIGHT_SELECT", "details": {"flight_id": prev_fid}}
            resp_text = (
                f"Confirmed. Switched active flight to {target_fid} ({obs_after['engine_or_aircraft']}, {obs_after['operating_mode']}) "
                f"and reset stream to frame #1/{obs_after['total_records']}. Stale buffers from {prev_fid} cleared."
            )
            evidence.append({
                "label": "Active Flight Verified",
                "value": target_fid,
                "unit": "",
                "origin": obs_after["operating_mode"],
                "validity": "VERIFIED",
                "source": obs_after["dataset_source"],
                "timestamp": f"T+{obs_after['current_timestamp_sec']:.1f}s",
            })
            return {
                "verified": True,
                "response_text": resp_text,
                "action": {"type": "select_flight", "action": "select_flight", "flight_id": target_fid, "result": res},
                "data": res,
                "undo_action": undo_action,
                "client_actions": [{"type": "select_flight", "flight_id": target_fid}, {"type": "sync_flight_state"}],
                "evidence": evidence,
                "citations": [f"/api/v1/flights/{target_fid}/select", "/api/v1/flights/state"],
            }

        return {
            "verified": False,
            "response_text": f"Unsupported pending action type: {action_type}",
            "action": None,
            "data": None,
            "undo_action": None,
            "client_actions": [],
            "evidence": [],
            "citations": [],
        }

    def process_query(
        self,
        user_text: str,
        client_context: Optional[Dict[str, Any]] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        turn_id = request_id or str(uuid.uuid4())[:8]
        active_session_id = session_id or "default"

        # STEP 1: OBSERVE authorized live state
        obs = self.project_ctx.capture_observation(client_context)
        shift_info = self.context_mgr.sync_live_context(obs["flight_id"], obs["client_context"]["current_page"])
        provenance = self._make_provenance(obs, shift_info)

        # Idempotency guard against duplicate speech transcripts or HTTP retries
        cached = self.context_mgr.check_idempotency(request_id, user_text, current_index=obs["current_index"])
        if cached:
            return cached

        # STEP 2: INTERPRET
        intent_res = self.intent_clf.classify(user_text)
        entities = self.entity_ext.extract(user_text)
        intent = intent_res.intent

        # Handle two-phase pending confirmation or cancellation first
        pending = self.context_mgr.get_pending_action()
        if pending and intent in (IntentCategory.CONFIRM_ACTION, IntentCategory.CANCEL_ACTION):
            self.context_mgr.clear_pending_action()
            if intent == IntentCategory.CANCEL_ACTION:
                resp = {
                    "turn_id": turn_id,
                    "intent": "CANCELLED_ACTION",
                    "confidence": intent_res.confidence,
                    "entities": entities,
                    "capability_id": pending.get("capability_id", "unknown"),
                    "permission_class": PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value,
                    "response_text": "Action cancelled. Standing by with no system changes.",
                    "requires_confirmation": False,
                    "confirmation_prompt": None,
                    "action": None,
                    "data": None,
                    "provenance": provenance,
                    "evidence": [],
                    "citations": [],
                    "verification": {"verified": True, "checked_at": self._utc_now(), "check_summary": "Pending action discarded; zero mutation."},
                    "undo_action": None,
                    "client_actions": [],
                    "deduplicated": False,
                }
                self.context_mgr.record_turn(turn_id, user_text, "CANCELLED_ACTION", entities, resp["response_text"], obs["flight_id"], obs["client_context"]["current_page"])
                self.context_mgr.store_idempotent_result(request_id, user_text, resp)
                return resp

            # Execute confirmed Class 2 action + Verify
            exec_out = self._execute_verified_class2_action(pending["action_type"], pending["details"], obs)
            # Re-capture updated provenance post-action
            obs_post = self.project_ctx.capture_observation(client_context)
            prov_post = self._make_provenance(obs_post, shift_info)
            if exec_out.get("undo_action"):
                self.context_mgr.set_undo_action(exec_out["undo_action"])

            resp = {
                "turn_id": turn_id,
                "intent": "CONFIRMED_ACTION",
                "confidence": intent_res.confidence,
                "entities": entities,
                "capability_id": pending.get("capability_id", "control_stream"),
                "permission_class": PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value,
                "response_text": exec_out["response_text"],
                "requires_confirmation": False,
                "confirmation_prompt": None,
                "action": exec_out["action"],
                "data": exec_out["data"],
                "provenance": prov_post,
                "evidence": exec_out["evidence"],
                "citations": exec_out["citations"],
                "verification": {
                    "verified": exec_out["verified"],
                    "checked_at": self._utc_now(),
                    "check_summary": f"Post-action state readback verified on {obs_post['flight_id']}.",
                },
                "undo_action": exec_out["undo_action"],
                "client_actions": exec_out["client_actions"],
                "deduplicated": False,
            }
            self.context_mgr.record_turn(turn_id, user_text, "CONFIRMED_ACTION", entities, resp["response_text"], obs_post["flight_id"], obs_post["client_context"]["current_page"])
            self.context_mgr.store_idempotent_result(request_id, user_text, resp)
            return resp

        # STEP 3 & 4 & 5 & 6: PLAN -> AUTHORIZE -> ACT -> VERIFY
        capability_id = "list_capabilities"
        permission_class = PermissionClass.CLASS_1_READ_DISPLAY.value
        response_text = ""
        action_payload: Optional[Dict[str, Any]] = None
        data_payload: Any = None
        requires_confirmation = False
        confirmation_prompt: Optional[str] = None
        evidence: List[Dict[str, Any]] = []
        citations: List[str] = []
        client_actions: List[Dict[str, Any]] = []
        undo_action: Optional[Dict[str, Any]] = None
        verify_summary = f"Live state readback from {obs['flight_id']} @ T+{obs['current_timestamp_sec']:.1f}s ({obs['operating_mode']})."
        verified_ok = True

        shift_prefix = ""
        if shift_info["shifted"] and intent in (IntentCategory.QUERY_SENSOR_VALUE, IntentCategory.QUERY_SENSOR_LIMIT, IntentCategory.QUERY_COMPARE_BASELINE):
            shift_prefix = f"Note: {'; '.join(shift_info['shift_reasons'])}. Answering for current flight {obs['flight_id']}. "

        # ---- CLASS 3: STRICTLY PROHIBITED ----
        if intent == IntentCategory.COMMAND_PROHIBITED:
            capability_id = "hardware_actuation_or_flight_control"
            permission_class = PermissionClass.CLASS_3_PROHIBITED.value
            response_text = (
                "Request refused by SPECTAR safety policy: I cannot send commands to aircraft/hardware actuators, "
                "delete persistent audit history, alter certified EASA TCDS limits through chat, or issue flight/airworthiness clearance. "
                "Safe alternative: I can inspect live monitoring values, check documented limits, or open the System Settings view for authorized manual review."
            )
            citations = ["Safety Policy Class 3 Boundary", "/api/v1/settings/configuration"]
            verify_summary = "Class 3 action blocked; zero state change performed."

        # ---- CLASS 2: UNDO LAST REVERSIBLE ACTION ----
        elif intent == IntentCategory.COMMAND_UNDO:
            prev_undo = self.context_mgr.get_undo_action()
            capability_id = "control_stream"
            permission_class = PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value
            if not prev_undo:
                response_text = "There is no recent reversible SPECTAR action available to undo."
                verify_summary = "Undo stack empty; no action taken."
            elif prev_undo.get("action_type") == "CLIENT_CHART":
                old_ch = prev_undo["details"].get("channels") or ["engine_speed_rpm"]
                client_actions.append({"type": "select_chart_channels", "channels": old_ch})
                self.context_mgr.set_undo_action(None)
                response_text = f"Undone. Restored Live Monitoring chart selection to {', '.join(old_ch)}."
                verify_summary = "Restored previous chart channel selection."
            else:
                exec_out = self._execute_verified_class2_action(prev_undo["action_type"], prev_undo["details"], obs)
                self.context_mgr.set_undo_action(None)
                verified_ok = exec_out["verified"]
                response_text = f"Undone ({prev_undo.get('label', 'revert')}): {exec_out['response_text']}"
                action_payload = exec_out["action"]
                data_payload = exec_out["data"]
                evidence = exec_out["evidence"]
                citations = exec_out["citations"]
                client_actions = exec_out["client_actions"]
                verify_summary = "Undo action executed and verified."

        # ---- CLASS 2: FLIGHT SELECTION ----
        elif intent == IntentCategory.COMMAND_FLIGHT_SELECT:
            capability_id = "select_flight"
            permission_class = PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value
            target_fid = entities.get("flight_id")
            known_ids = [f["flight_id"] for f in obs["all_flights"]]
            if not target_fid or target_fid not in known_ids:
                response_text = (
                    f"Please specify a valid flight ID from the repository. Available flights are: {', '.join(known_ids)}."
                )
                verified_ok = False
                verify_summary = "Clarification requested for target flight_id."
            elif target_fid == obs["flight_id"]:
                response_text = f"{target_fid} is already the active flight (frame #{obs['current_index']}/{obs['total_records']}). Say 'reset replay' if you want to restart from frame #1."
                citations = ["/api/v1/flights/state"]
            else:
                target_meta = next((f for f in obs["all_flights"] if f["flight_id"] == target_fid), {})
                requires_confirmation = True
                confirmation_prompt = (
                    f"Confirm: Switch active flight from {obs['flight_id']} to {target_fid} "
                    f"({target_meta.get('title', target_fid)}, {target_meta.get('record_count', '?')} frames)? Current replay progress will reset."
                )
                response_text = confirmation_prompt
                self.context_mgr.set_pending_action(
                    action_type="FLIGHT_SELECT",
                    details={"flight_id": target_fid},
                    prompt=confirmation_prompt,
                    capability_id="select_flight",
                    bound_flight_id=obs["flight_id"],
                )
                action_payload = {"type": "request_confirmation", "action": f"select_flight:{target_fid}"}
                citations = [f"/api/v1/flights/{target_fid}/metadata"]
                verify_summary = "Confirmation preview staged; flight switch awaits operator authorization."

        # ---- CLASS 2: REPLAY / STREAM CONTROL ----
        elif intent == IntentCategory.COMMAND_REPLAY_CONTROL:
            capability_id = "control_stream"
            permission_class = PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value
            act = entities.get("replay_action", "start")
            spd = entities.get("speed_multiplier")
            seek_idx = entities.get("seek_index")

            if act in ("pause", "step"):
                # Safe, non-destructive pause / single-step applies immediately with undo + verification
                exec_out = self._execute_verified_class2_action("REPLAY_CONTROL", {"action": act}, obs)
                verified_ok = exec_out["verified"]
                response_text = exec_out["response_text"]
                action_payload = exec_out["action"]
                data_payload = exec_out["data"]
                undo_action = exec_out["undo_action"]
                if undo_action:
                    self.context_mgr.set_undo_action(undo_action)
                client_actions = exec_out["client_actions"]
                evidence = exec_out["evidence"]
                citations = exec_out["citations"]
                verify_summary = "Stream action verified via post-action state check."
            else:
                # Start/stop/reset/resume/seek/speed stage preview confirmation
                detail_msg = ""
                if act == "speed":
                    if spd is None or spd < 0.25 or spd > 50.0:
                        response_text = "Cannot set playback speed: please specify a multiplier between 0.25x and 50x."
                        verified_ok = False
                    else:
                        detail_msg = f"change {obs['flight_id']} replay speed from {obs['speed_multiplier']}x to {spd}x"
                elif act == "seek":
                    max_idx = max(0, obs["total_records"] - 1)
                    if seek_idx is None or seek_idx < 0 or seek_idx > max_idx:
                        response_text = f"Cannot seek to index {seek_idx}: valid indices for {obs['flight_id']} are 0 through {max_idx}."
                        verified_ok = False
                    else:
                        detail_msg = f"seek {obs['flight_id']} to frame index {seek_idx}"
                else:
                    spd_note = f" at {spd}x speed" if spd else ""
                    detail_msg = f"{act} the historical telemetry replay session on {obs['flight_id']}{spd_note}"

                if detail_msg:
                    requires_confirmation = True
                    if act == "start" and spd is None:
                        confirmation_prompt = f"Confirm: Do you want to {act} the historical telemetry replay session?"
                    else:
                        confirmation_prompt = f"Confirm: Do you want to {detail_msg}?"
                    response_text = confirmation_prompt
                    self.context_mgr.set_pending_action(
                        action_type="REPLAY_CONTROL",
                        details={"action": act, "speed_multiplier": spd, "seek_index": seek_idx},
                        prompt=confirmation_prompt,
                        capability_id="control_stream",
                        bound_flight_id=obs["flight_id"],
                    )
                    action_payload = {"type": "request_confirmation", "action": act}
                    citations = ["/api/v1/flights/state"]
                    verify_summary = "Preview confirmation staged for Class 2 stream change."

        # ---- CLASS 2 (REVERSIBLE DISPLAY): LIVE CHART CHANNEL CONTROL ----
        elif intent == IntentCategory.COMMAND_CHART_CONTROL:
            capability_id = "adjust_chart_channel"
            permission_class = PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value
            requested = entities.get("sensor_channels") or []
            if not requested:
                # Infer relevant channel from recent conversation or fault context
                faults = (obs.get("fault_diagnosis") or {}).get("active_faults") or []
                if self.context_mgr.last_sensor_channel:
                    requested = [self.context_mgr.last_sensor_channel]
                elif faults and "OIL" in faults[0].get("fault_code", ""):
                    requested = ["oil_pressure_bar", "oil_temperature_c"]
                elif faults and "THERMAL" in faults[0].get("fault_code", ""):
                    requested = ["cylinder_head_temperature_c", "oil_temperature_c"]
                else:
                    requested = ["engine_speed_rpm", "cylinder_head_temperature_c"]

            avail = [k for k, v in obs["live_channels"].items() if v.get("data_origin") != "UNAVAILABLE"]
            valid_req = [ch for ch in requested if ch in avail]
            if not valid_req:
                response_text = (
                    f"Cannot plot {', '.join(requested)}: channel(s) are UNAVAILABLE on {obs['flight_id']}. "
                    f"Available measured channels on this flight: {', '.join(avail[:8])}."
                )
                verified_ok = False
            else:
                prev_ch = obs["client_context"].get("selected_chart_channels") or ["engine_speed_rpm", "cylinder_head_temperature_c"]
                self.context_mgr.set_undo_action({"label": "Restore Previous Chart", "action_type": "CLIENT_CHART", "details": {"channels": prev_ch}})
                undo_action = self.context_mgr.get_undo_action()
                client_actions = [
                    {"type": "select_chart_channels", "channels": valid_req},
                    {"type": "navigate", "target_page": "live-telemetry"},
                ]
                action_payload = {"type": "navigate", "target_page": "live-telemetry"}
                data_payload = {"selected_channels": valid_req}
                evidence = [
                    {
                        "label": ch,
                        "value": obs["live_channels"][ch].get("value"),
                        "unit": obs["live_channels"][ch].get("unit"),
                        "origin": obs["live_channels"][ch].get("data_origin"),
                        "validity": obs["live_channels"][ch].get("validity"),
                        "source": obs["dataset_source"],
                        "timestamp": f"T+{obs['current_timestamp_sec']:.1f}s",
                    }
                    for ch in valid_req
                ]
                citations = ["/api/v1/flights/state", "LiveMonitoringPage Chart"]
                response_text = (
                    f"Opened Live Monitoring and switched waveform plot to {', '.join(valid_req)} on {obs['flight_id']} "
                    f"({obs['operating_mode']}, {len(obs['rolling_history'])} buffered frames)."
                )
                verify_summary = f"Confirmed {', '.join(valid_req)} exist in {obs['flight_id']} measured channels."

        # ---- CLASS 1: NAVIGATION ----
        elif intent == IntentCategory.COMMAND_NAVIGATION:
            capability_id = "navigate_view"
            target_page = entities.get("target_page")
            if not target_page or target_page not in SCREEN_CATALOG:
                response_text = f"I could not identify a supported screen to open. Available views: {', '.join(SCREEN_CATALOG.keys())}."
                verified_ok = False
            else:
                scr = SCREEN_CATALOG[target_page]
                response_text = f"Opening {scr['title']} page."
                action_payload = {"type": "navigate", "target_page": target_page}
                client_actions = [{"type": "navigate", "target_page": target_page}]
                citations = scr["data_sources"]
                verify_summary = f"Validated target route '{target_page}' in SCREEN_CATALOG."

        # ---- CLASS 1: TELEMETRY VALUE LOOKUP ----
        elif intent == IntentCategory.QUERY_SENSOR_VALUE:
            capability_id = "inspect_sensor"
            sensor = entities.get("sensor_channel")
            if not sensor and entities.get("generic_temperature_query"):
                if self.context_mgr.last_sensor_channel in THERMAL_CHANNELS:
                    sensor = self.context_mgr.last_sensor_channel
                else:
                    sensor = "cylinder_head_temperature_c"
            if not sensor:
                sensor = self.context_mgr.last_sensor_channel or "engine_speed_rpm"
            entities["sensor_channel"] = sensor

            ev = self.tool_reg.get_sensor_value(sensor, obs=obs)
            data_payload = ev
            response_text = shift_prefix + self.resp_gen.generate_sensor_response(sensor, ev)
            evidence = [{
                "label": ev.get("display_name", sensor),
                "value": ev.get("value") if ev.get("value") is not None else "UNAVAILABLE",
                "unit": ev.get("unit", ""),
                "origin": ev.get("data_origin", "UNAVAILABLE"),
                "validity": ev.get("validity", "UNAVAILABLE"),
                "source": ev.get("original_column") or ev.get("source", ""),
                "timestamp": f"T+{ev.get('timestamp_sec', 0.0):.1f}s",
            }]
            citations = ["/api/v1/flights/state", ev.get("source", "")]

        # ---- CLASS 1: LIMIT / SAFETY CHECK ----
        elif intent == IntentCategory.QUERY_SENSOR_LIMIT:
            capability_id = "check_sensor_limit"
            sensor = entities.get("sensor_channel")
            if not sensor and entities.get("generic_temperature_query"):
                if self.context_mgr.last_sensor_channel in THERMAL_CHANNELS:
                    sensor = self.context_mgr.last_sensor_channel
                else:
                    sensor = "cylinder_head_temperature_c"
            if not sensor:
                sensor = self.context_mgr.last_sensor_channel or "cylinder_head_temperature_c"
            entities["sensor_channel"] = sensor

            chk = self.tool_reg.check_sensor_limit(sensor, obs=obs)
            data_payload = chk
            response_text = shift_prefix + self.resp_gen.generate_limit_check_response(sensor, chk)
            evidence = [{
                "label": f"{chk.get('display_name', sensor)} Limit Check",
                "value": chk.get("value") if chk.get("value") is not None else "UNAVAILABLE",
                "unit": chk.get("unit", ""),
                "origin": chk.get("data_origin", "UNAVAILABLE"),
                "validity": "WITHIN_LIMIT" if chk.get("within_limit") else ("EXCEEDED" if chk.get("can_determine") else "CANNOT_DETERMINE"),
                "source": chk.get("limit_source", "NONE"),
                "timestamp": f"T+{chk.get('timestamp_sec', 0.0):.1f}s",
            }]
            citations = [chk.get("limit_source", "configs/sensor_mapping.yaml"), "/api/v1/settings/configuration"]

        # ---- CLASS 1: SCREEN & DATA-BASIS EXPLANATION ----
        elif intent == IntentCategory.QUERY_SCREEN_EXPLANATION:
            capability_id = "explain_current_screen"
            target = entities.get("target_page") or obs["client_context"]["current_page"]
            scr = SCREEN_CATALOG.get(target, SCREEN_CATALOG["overview"])
            avail_cnt = sum(1 for v in obs["live_channels"].values() if v.get("data_origin") != "UNAVAILABLE")
            data_payload = {"screen": scr, "flight_id": obs["flight_id"], "operating_mode": obs["operating_mode"], "dataset_source": obs["dataset_source"]}
            response_text = (
                f"You are viewing {scr['title']}. It measures: {scr['measures']} "
                f"Data basis right now: {obs['flight_id']} ({obs['engine_or_aircraft']}, {obs['operating_mode']}) "
                f"sourced from '{obs['dataset_source']}' at T+{obs['current_timestamp_sec']:.1f}s ({avail_cnt} active channels, "
                f"completeness {obs['flight_meta'].get('completeness_pct', 0)}%)."
            )
            evidence = [{
                "label": scr["title"],
                "value": obs["flight_id"],
                "unit": obs["operating_mode"],
                "origin": obs["operating_mode"],
                "validity": obs["flight_meta"].get("validation_status", "VERIFIED"),
                "source": obs["dataset_source"],
                "timestamp": f"T+{obs['current_timestamp_sec']:.1f}s",
            }]
            citations = scr["data_sources"]

        # ---- CLASS 1: RECENT CHANGES ----
        elif intent == IntentCategory.QUERY_RECENT_CHANGES:
            capability_id = "summarize_recent_changes"
            chg = self.project_ctx.get_recent_changes(obs)
            data_payload = chg
            deltas = chg.get("step_deltas") or {}
            evts = chg.get("recent_events") or []
            eh = obs.get("engine_health") or {}
            faults = (obs.get("fault_diagnosis") or {}).get("active_faults") or []

            parts: List[str] = []
            if deltas:
                d_str = ", ".join(f"{k}: {v['delta']:+.2f}" for k, v in list(deltas.items())[:4])
                parts.append(f"Latest step telemetry changes: {d_str}.")
            if faults:
                parts.append(f"Active fault factor affecting health/risk: {faults[0].get('fault_name')} ({faults[0].get('severity')}).")
            elif isinstance(eh.get("delta_ehi"), (int, float)) and abs(eh["delta_ehi"]) > 0:
                parts.append(f"EHI changed by {eh['delta_ehi']:+.2f} points (classification: {eh.get('classification')}).")
            if evts:
                parts.append(f"Latest audit log event: [{evts[0].get('module')}] {evts[0].get('message')}.")
            if not parts:
                parts.append(
                    f"Stream on {obs['flight_id']} is currently {obs['stream_status']} at frame #{obs['current_index']}/{obs['total_records']} "
                    f"(T+{obs['current_timestamp_sec']:.1f}s) with steady parameters over {chg['rolling_window_frames']} buffered frame(s)."
                )
            response_text = " ".join(parts)
            citations = ["/api/v1/flights/history", "/api/v1/flights/state"]

        # ---- CLASS 1: COMPARE WITH BASELINE ----
        elif intent == IntentCategory.QUERY_COMPARE_BASELINE:
            capability_id = "compare_with_baseline"
            comp = self.project_ctx.compare_with_baseline(obs)
            data_payload = comp
            if not comp.get("comparable"):
                response_text = (
                    f"Cannot perform propulsion channel comparison between {obs['flight_id']} and {comp.get('baseline_flight_id', 'baseline')}: "
                    f"{comp.get('note') or comp.get('reason', 'No overlapping propulsion metrics.')}"
                )
            elif comp.get("same_record"):
                response_text = f"Active flight {obs['flight_id']} IS the nominal baseline record. Switch to a fault/thermal flight (e.g. FLIGHT-002 or SIM-AE330-003) to compare against it."
            else:
                rows = comp["comparisons"]
                summary = "; ".join(
                    f"{r['display_name']}: {r['active_value']} vs baseline {r['baseline_at_matched_t']} {r['unit']} ({r['delta_at_matched_t']:+.2f})"
                    for r in rows[:4]
                )
                response_text = (
                    f"Comparison [{comp['basis']}]: {summary}. "
                    f"(Active: {obs['flight_id']} [{obs['operating_mode']}], Baseline: {comp['baseline_flight_id']} [{comp['baseline_category']}])."
                )
                for r in rows[:4]:
                    evidence.append({
                        "label": r["display_name"],
                        "value": f"{r['active_value']} vs {r['baseline_at_matched_t']}",
                        "unit": r["unit"],
                        "origin": "COMPARISON",
                        "validity": f"Δ {r['delta_at_matched_t']:+.2f}",
                        "source": f"{obs['flight_id']} vs {comp['baseline_flight_id']}",
                        "timestamp": f"T+{obs['current_timestamp_sec']:.1f}s",
                    })
            citations = [f"/api/v1/flights/{obs['flight_id']}/metadata", f"/api/v1/flights/{comp.get('baseline_flight_id', 'FLIGHT-001')}/metadata"]

        # ---- CLASS 1: LIST FLIGHTS ----
        elif intent == IntentCategory.QUERY_FLIGHT_CATALOG:
            capability_id = "list_flights"
            flights = obs["all_flights"]
            real = [f["flight_id"] for f in flights if f.get("category") == "A_ACTUAL_FLIGHT"]
            sims = [f["flight_id"] for f in flights if f.get("category") != "A_ACTUAL_FLIGHT"]
            data_payload = {"active_flight_id": obs["flight_id"], "flights": flights}
            response_text = (
                f"Active flight is {obs['flight_id']} ({obs['operating_mode']}). "
                f"Catalog contains {len(real)} Category A real recorded flights ({', '.join(real)}) and "
                f"{len(sims)} Category D calibrated simulations ({', '.join(sims)})."
            )
            citations = ["/api/v1/flights"]

        # ---- CLASS 1: LIST CAPABILITIES ----
        elif intent == IntentCategory.QUERY_CAPABILITIES:
            capability_id = "list_capabilities"
            grouped = self.cap_reg.list_grouped()
            c1 = [c["capability_id"] for c in grouped.get(PermissionClass.CLASS_1_READ_DISPLAY.value, [])]
            c2 = [c["capability_id"] for c in grouped.get(PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value, [])]
            c3 = [c["capability_id"] for c in grouped.get(PermissionClass.CLASS_3_PROHIBITED.value, [])]
            data_payload = grouped
            response_text = (
                f"SPECTAR currently exposes {len(c1)} Class 1 immediate read/navigation tools ({', '.join(c1[:6])}...), "
                f"{len(c2)} Class 2 reversible controls with confirmation/undo ({', '.join(c2)}), "
                f"and {len(c3)} Class 3 blocked safety boundaries (no physical hardware actuation or history deletion)."
            )
            citations = ["/api/v1/voice/capabilities"]

        # ---- CLASS 1: SYSTEM / HARDWARE / MODE STATUS ----
        elif intent == IntentCategory.QUERY_SYSTEM_STATUS:
            capability_id = "explain_current_screen"
            data_payload = provenance
            response_text = (
                f"SPECTAR is ONLINE in {obs['operating_mode']} mode ({obs['source_banner']}). "
                f"Hardware connected: {obs['hardware_connected']}. Active flight: {obs['flight_id']} ({obs['stream_status']}, "
                f"frame #{obs['current_index']}/{obs['total_records']} @ T+{obs['current_timestamp_sec']:.1f}s, {obs['speed_multiplier']}x)."
            )
            citations = ["/api/v1/flights/state", "/api/v1/health"]

        # ---- CLASS 1: ENGINE HEALTH / DIGITAL TWIN / FAULTS / PREDICTIVE / MISSION / QUALITY / HISTORY / REPORT ----
        elif intent == IntentCategory.QUERY_ENGINE_STATUS:
            capability_id = "explain_engine_health"
            data_payload = self.tool_reg.get_engine_health(obs=obs)
            response_text = self.resp_gen.generate_engine_status_response(data_payload)
            citations = ["/api/v1/flights/state"]
            ehi_v = data_payload.get("composite_ehi")
            evidence = [{"label": "Composite EHI", "value": ehi_v if ehi_v is not None else "OMITTED", "unit": "/100" if ehi_v is not None else "", "origin": obs["operating_mode"], "validity": data_payload.get("health_category", ""), "source": obs["dataset_source"], "timestamp": f"T+{obs['current_timestamp_sec']:.1f}s"}]

        elif intent == IntentCategory.QUERY_DIGITAL_TWIN:
            capability_id = "inspect_digital_twin"
            data_payload = self.tool_reg.get_digital_twin_state(obs=obs)
            response_text = self.resp_gen.generate_digital_twin_response(data_payload)
            citations = ["/api/v1/flights/state (digital_twin)"]

        elif intent == IntentCategory.QUERY_FAULT_DIAGNOSIS:
            capability_id = "inspect_faults"
            data_payload = self.tool_reg.get_fault_diagnosis(obs=obs)
            response_text = self.resp_gen.generate_fault_diagnosis_response(data_payload)
            citations = ["/api/v1/flights/state (fault_diagnosis)"]

        elif intent == IntentCategory.QUERY_PREDICTIVE_TRENDS:
            capability_id = "inspect_predictive_trends"
            data_payload = self.tool_reg.get_predictive_trends(obs=obs)
            response_text = self.resp_gen.generate_predictive_response(data_payload)
            citations = ["/api/v1/flights/state (predictive_analysis)"]

        elif intent == IntentCategory.QUERY_MISSION_RISK:
            capability_id = "inspect_mission_risk"
            data_payload = self.tool_reg.get_mission_risk(obs=obs)
            response_text = self.resp_gen.generate_mission_risk_response(data_payload)
            citations = ["/api/v1/flights/state (mission_reliability)"]

        elif intent == IntentCategory.QUERY_SENSOR_QUALITY:
            capability_id = "inspect_sensor_quality"
            data_payload = self.tool_reg.get_sensor_quality(obs=obs)
            response_text = self.resp_gen.generate_sensor_quality_response(data_payload)
            citations = [f"/api/v1/flights/{obs['flight_id']}/metadata", "/api/v1/flights/state"]

        elif intent == IntentCategory.QUERY_HISTORICAL_EVENTS:
            capability_id = "summarize_recent_changes"
            evts = self.tool_reg.get_recent_events(limit=5, flight_id=obs["flight_id"])
            data_payload = evts
            if not evts:
                response_text = f"No abnormal operational events logged yet for {obs['flight_id']}."
            else:
                response_text = f"Retrieved {len(evts)} recent audit event(s) for {obs['flight_id']}. Latest: {evts[0].get('message', 'Nominal entry')}."
            citations = ["/api/v1/flights/history"]

        elif intent == IntentCategory.QUERY_REPORT_SUMMARY:
            capability_id = "generate_report_preview"
            rep = self.tool_reg.get_report_summary(flight_id=obs["flight_id"])
            data_payload = rep
            eh = rep.get("6_engine_health_index", {})
            mr = rep.get("11_mission_reliability_assessment", {})
            flts = rep.get("9_fault_diagnosis_events", [])
            fmt = entities.get("export_format")
            if fmt:
                client_actions = [{"type": "export_report", "flight_id": obs["flight_id"], "format": fmt}]
            response_text = (
                f"Flight debrief summary for {obs['flight_id']} ({rep.get('3_flight_duration', {}).get('frames_processed')} frames processed): "
                f"EHI {eh.get('ehi', 'OMITTED')} ({eh.get('classification')}), {len(flts)} fault event(s), mission decision {mr.get('mission_decision')}."
            )
            citations = [f"/api/v1/flights/{obs['flight_id']}/report"]

        elif intent == IntentCategory.WAKE_ACTIVATED:
            capability_id = "list_capabilities"
            response_text = (
                f"{self.intent_clf.wake_phrase} is listening on {obs['flight_id']} ({obs['operating_mode']}). "
                "Please state your telemetry question, engine check, or supported command."
            )
            citations = ["/api/v1/voice/status"]

        else:
            # Grounded helpful clarification listing real live context (no fake engine-health fallback)
            response_text = (
                f"I did not match '{user_text}' to a specific registered tool on {obs['flight_id']} ({obs['operating_mode']}). "
                "Please clarify whether you want a live sensor value (RPM, CHT, oil pressure, EGT), engine health, "
                "Digital Twin residuals, active faults, baseline comparison, or say 'list capabilities'."
            )
            citations = ["/api/v1/voice/capabilities"]

        try:
            _spectar_logger.info(
                f"Voice turn {turn_id} resolved -> intent={intent.value}, capability={capability_id}",
                extra={
                    "subsystem": "VOICE_AGENT",
                    "extra_data": {
                        "interaction_id": turn_id,
                        "session_id": active_session_id,
                        "flight_id": obs["flight_id"],
                        "wake_detected": intent_res.wake_word_detected,
                        "intent": intent.value,
                        "capability_id": capability_id,
                        "verified": verified_ok,
                    },
                },
            )
        except Exception:
            pass

        # Record conversational turn & save idempotent copy
        self.context_mgr.record_turn(
            turn_id=turn_id,
            utterance=user_text,
            intent=intent.value,
            entities=entities,
            response=response_text,
            flight_id=obs["flight_id"],
            current_page=obs["client_context"]["current_page"],
        )

        result = {
            "turn_id": turn_id,
            "interaction_id": turn_id,
            "session_id": active_session_id,
            "intent": intent.value,
            "confidence": intent_res.confidence,
            "entities": entities,
            "capability_id": capability_id,
            "permission_class": permission_class,
            "response_text": response_text,
            "requires_confirmation": requires_confirmation,
            "confirmation_prompt": confirmation_prompt,
            "action": action_payload,
            "data": data_payload,
            "provenance": provenance,
            "evidence": evidence,
            "citations": citations,
            "verification": {
                "verified": verified_ok,
                "checked_at": self._utc_now(),
                "check_summary": verify_summary,
            },
            "undo_action": undo_action,
            "client_actions": client_actions,
            "deduplicated": False,
        }
        self.context_mgr.store_idempotent_result(request_id, user_text, result)
        return result


default_agent_orchestrator = AgentOrchestrator()
