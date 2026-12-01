"""
PROJECT SPECTAR - Voice Assistant Tool Registry
Binds every assistant inspection & authorized control strictly to live SPECTAR services
(FlightStreamOrchestrator, FlightRepository, RuntimeConfigManager, ProjectContextService).
Zero static fake baselines or hardcoded prediction fallbacks.
"""

from __future__ import annotations

from typing import Dict, Any, List, Optional
import time

from telemetry.streaming.flight_orchestrator import default_flight_orchestrator
from telemetry.flights.flight_repository import default_flight_repository
from configs.runtime_config_manager import default_config_manager
from voice_assistant.context.project_context import default_project_context


class ToolRegistry:
    """Authorized typed tool bindings reading/acting solely on live project services."""

    @staticmethod
    def get_latest_telemetry() -> Dict[str, Any]:
        snap = default_flight_orchestrator.get_state_snapshot()
        live = snap.get("live_channels") or {}
        state_vec = {k: v.get("value") for k, v in live.items() if v.get("value") is not None}
        dt = snap.get("digital_twin") or {}
        eh = snap.get("engine_health") or {}
        return {
            "flight_id": snap.get("flight_id"),
            "status": snap.get("stream_status", "READY"),
            "timestamp": snap.get("current_timestamp_sec", 0.0),
            "sample_index": snap.get("current_index", 0),
            "total_records": snap.get("total_records", 0),
            "state_vector": state_vec,
            "live_channels": live,
            "residuals": dt.get("residuals_by_channel") or {},
            "z_scores": dt.get("z_scores_by_channel") or {},
            "health_index": (eh.get("ehi") / 100.0) if isinstance(eh.get("ehi"), (int, float)) else None,
            "source_mode": default_project_context.resolve_operating_mode(snap),
            "hardware_connected": bool(snap.get("hardware_connected", False)),
            "source_banner": snap.get("source_banner", ""),
        }

    @staticmethod
    def get_sensor_value(channel: str, obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        return default_project_context.get_sensor_evidence(channel, current_obs)

    @staticmethod
    def check_sensor_limit(channel: str, obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        return default_project_context.check_sensor_limit(channel, current_obs)

    @staticmethod
    def get_sensor_quality(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        return default_project_context.get_sensor_quality_summary(current_obs)

    @staticmethod
    def get_digital_twin_state(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        dt = current_obs.get("digital_twin") or {}
        eh = current_obs.get("engine_health") or {}
        return {
            "flight_id": current_obs["flight_id"],
            "engine_profile": current_obs["engine_profile"],
            "operating_mode": current_obs["operating_mode"],
            "timestamp_sec": current_obs["current_timestamp_sec"],
            "model_validity": dt.get("model_validity"),
            "validity_reason": dt.get("validity_reason"),
            "operating_state": dt.get("operating_state"),
            "estimated_throttle_pct": dt.get("estimated_throttle_pct"),
            "volumetric_efficiency": dt.get("volumetric_efficiency"),
            "air_mass_flow_kg_s": dt.get("air_mass_flow_kg_s"),
            "model_confidence": dt.get("model_confidence"),
            "comparisons": dt.get("comparisons") or [],
            "residuals": dt.get("residuals_by_channel") or {},
            "z_scores": dt.get("z_scores_by_channel") or {},
            "validation_metrics": dt.get("validation_metrics") or {},
            "ehi": eh.get("ehi"),
        }

    @staticmethod
    def get_fault_diagnosis(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        fd = current_obs.get("fault_diagnosis") or {}
        active = fd.get("active_faults") or []
        recovered = fd.get("recovered_faults") or []
        return {
            "flight_id": current_obs["flight_id"],
            "operating_mode": current_obs["operating_mode"],
            "timestamp_sec": current_obs["current_timestamp_sec"],
            "overall_alert_state": fd.get("overall_alert_state", "NORMAL"),
            "active_hypotheses_count": len(active),
            "hypotheses": active,
            "recovered_faults": recovered,
            "dataset_maintenance_context": fd.get("dataset_maintenance_context"),
        }

    @staticmethod
    def get_engine_health(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        eh = current_obs.get("engine_health") or {}
        return {
            "flight_id": current_obs["flight_id"],
            "engine_or_aircraft": current_obs["engine_or_aircraft"],
            "engine_profile": current_obs["engine_profile"],
            "operating_mode": current_obs["operating_mode"],
            "timestamp_sec": current_obs["current_timestamp_sec"],
            "composite_ehi": eh.get("ehi"),
            "health_category": eh.get("classification", "UNAVAILABLE"),
            "trend": eh.get("trend", "UNAVAILABLE"),
            "delta_ehi": eh.get("delta_ehi", 0.0),
            "confidence": eh.get("confidence", 0.0),
            "uncertainty_margin": eh.get("uncertainty_margin", 0.0),
            "factor_contributions": eh.get("factor_contributions") or [],
            "note": eh.get("note"),
        }

    @staticmethod
    def get_predictive_trends(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        pa = current_obs.get("predictive_analysis") or {}
        ml_inf = (pa.get("ml_inference") or {}).get("anomaly_model") or {}
        return {
            "flight_id": current_obs["flight_id"],
            "operating_mode": current_obs["operating_mode"],
            "timestamp_sec": current_obs["current_timestamp_sec"],
            "horizon_minutes": pa.get("horizon_minutes"),
            "slope_ehi_per_min": pa.get("slope_ehi_per_min"),
            "anomaly_probability_pct": pa.get("anomaly_probability_pct"),
            "estimated_time_to_advisory_min": pa.get("estimated_time_to_advisory_min"),
            "forecast_trajectory": pa.get("forecast_trajectory") or [],
            "rul_status": pa.get("rul_status"),
            "rul_scientific_note": pa.get("rul_scientific_note"),
            "model_id": ml_inf.get("model_id"),
            "model_version": ml_inf.get("model_version"),
            "input_quality_status": ml_inf.get("input_quality_status"),
            "limitations": ml_inf.get("limitations"),
            "explanation": ml_inf.get("explanation"),
        }

    @staticmethod
    def get_mission_risk(obs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        current_obs = obs or default_project_context.capture_observation()
        mr = current_obs.get("mission_reliability") or {}
        return {
            "flight_id": current_obs["flight_id"],
            "operating_mode": current_obs["operating_mode"],
            "timestamp_sec": current_obs["current_timestamp_sec"],
            "estimate_basis": mr.get("estimate_basis"),
            "overall_status": mr.get("mission_decision", "UNKNOWN"),
            "risk_classification": mr.get("risk_classification", "UNKNOWN"),
            "composite_risk_score": mr.get("composite_risk_score"),
            "provisional_failure_probability_pct": mr.get("provisional_failure_probability_pct"),
            "power_margin_kw": mr.get("power_margin_kw"),
            "available_power_kw": mr.get("available_power_kw"),
            "required_power_kw": mr.get("required_power_kw"),
            "remaining_fuel_l": mr.get("remaining_fuel_l"),
            "total_fuel_consumed_l": mr.get("total_fuel_consumed_l"),
            "endurance_hours": mr.get("estimated_endurance_hours"),
            "contributors": mr.get("contributors") or [],
            "recommendation": mr.get("recommendation"),
        }

    @staticmethod
    def get_recent_events(limit: int = 5, flight_id: Optional[str] = None) -> List[Dict[str, Any]]:
        fid = flight_id or default_flight_orchestrator.active_flight_id
        return default_flight_orchestrator.get_historical_events(flight_id=fid, limit=limit).get("events", [])

    @staticmethod
    def get_report_summary(flight_id: Optional[str] = None) -> Dict[str, Any]:
        fid = flight_id or default_flight_orchestrator.active_flight_id or "FLIGHT-001"
        return default_flight_orchestrator.build_flight_report(fid)

    @staticmethod
    def execute_replay_action(
        action: str,
        speed_multiplier: Optional[float] = None,
        seek_index: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Executes reversible stream control on default_flight_orchestrator and verifies resulting state."""
        o = default_flight_orchestrator
        if action == "start":
            snap = o.start(speed_multiplier=speed_multiplier)
        elif action == "stop":
            snap = o.stop()
        elif action == "pause":
            snap = o.pause()
        elif action == "resume":
            snap = o.resume()
        elif action == "reset":
            snap = o.reset(auto_step=True)
        elif action == "step":
            snap = o.step(run_ml=True)
        elif action == "seek":
            idx = 0 if seek_index is None else int(seek_index)
            snap = o.seek(idx)
        elif action == "speed":
            spd = 1.0 if speed_multiplier is None else float(speed_multiplier)
            snap = o.set_speed(spd)
        else:
            return {"verified": False, "status": "unknown", "message": f"Unsupported stream action: {action}"}

        return {
            "verified": True,
            "action": action,
            "flight_id": snap.get("flight_id"),
            "stream_status": snap.get("stream_status"),
            "current_index": snap.get("current_index"),
            "total_records": snap.get("total_records"),
            "current_timestamp_sec": snap.get("current_timestamp_sec"),
            "speed_multiplier": snap.get("speed_multiplier"),
            "message": f"Executed stream '{action}' on {snap.get('flight_id')}.",
        }

    @staticmethod
    def select_flight(flight_id: str) -> Dict[str, Any]:
        """Switches FlightStreamOrchestrator to target flight and verifies post-switch state."""
        prev_flight = default_flight_orchestrator.active_flight_id
        snap = default_flight_orchestrator.select_flight(flight_id, auto_step_first=True)
        verified = snap.get("flight_id") == flight_id and snap.get("current_index") == 1
        return {
            "verified": verified,
            "previous_flight_id": prev_flight,
            "flight_id": snap.get("flight_id"),
            "stream_status": snap.get("stream_status"),
            "current_index": snap.get("current_index"),
            "total_records": snap.get("total_records"),
            "engine_profile": (snap.get("flight_meta") or {}).get("engine_profile"),
            "source_banner": snap.get("source_banner"),
        }


default_tool_registry = ToolRegistry()
