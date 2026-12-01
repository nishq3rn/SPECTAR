"""
PROJECT SPECTAR — Authorized Live Project Context Service (Phase C)
Exposes only verified live telemetry, provenance, engine-specific limits, screen descriptions,
recent changes, ML model caveats, and non-mutating baseline comparisons from authoritative services.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

from configs.runtime_config_manager import default_config_manager
from telemetry.flights.flight_repository import default_flight_repository
from telemetry.streaming.flight_orchestrator import default_flight_orchestrator
from voice_assistant.capabilities.registry import default_capability_registry


SCREEN_CATALOG: Dict[str, Dict[str, Any]] = {
    "overview": {
        "page_id": "overview",
        "title": "Overview (Executive GCS)",
        "phase": "Executive Ground Control Station",
        "measures": "High-level propulsion summary: Composite EHI, primary crankshaft/pressure/thermal channels, active fault hypotheses, operating mode, and latest audit events.",
        "data_sources": ["/api/v1/flights/state", "/api/v1/flights/{id}/metadata", "/api/v1/flights/history"],
        "controllable": ["Switch active flight", "Start/pause/step replay stream", "Jump to detailed module tabs"],
    },
    "live-telemetry": {
        "page_id": "live-telemetry",
        "title": "Live Monitoring (Phase 8 Stream)",
        "phase": "Multi-Channel Streaming Console",
        "measures": "Synchronized time-series sensor waveforms, per-channel min/max/avg, trends, unit conversion provenance, and threshold compliance across available channels.",
        "data_sources": ["/api/v1/flights/state (live_channels & rolling_history)", "/api/v1/flights/ws"],
        "controllable": ["Select plotted chart channels", "Play/Pause/Resume/Stop/Reset/Step/Seek/Speed (0.25x-50x)"],
    },
    "digital-twin": {
        "page_id": "digital-twin",
        "title": "Digital Twin (Phase 7 MVEM)",
        "phase": "Mean Value Engine Model Synchronizer",
        "measures": "Measured sensor vectors vs physics-model expectations, innovation residuals, normalized z-scores, volumetric efficiency, air mass flow, and MAE/RMSE validation metrics.",
        "data_sources": ["/api/v1/flights/state (digital_twin)"],
        "controllable": ["Inspect cylinder schematic & residuals", "Switch active flight to compare twin validity"],
    },
    "engine-health": {
        "page_id": "engine-health",
        "title": "Engine Health (Phase 9 EHI)",
        "phase": "Factorized Health Index Decomposition",
        "measures": "Composite Engine Health Index (0-100), weighted subsystem contributions (thermal, lubrication, fuel, induction, mechanical), trend delta, and uncertainty margin.",
        "data_sources": ["/api/v1/flights/state (engine_health)"],
        "controllable": ["Inspect subsystem weights", "Advance replay or switch flight"],
    },
    "fault-diagnosis": {
        "page_id": "fault-diagnosis",
        "title": "Fault Diagnosis (Phase 9 Fusion)",
        "phase": "Multi-Layer Evidence & Fault Lifecycle",
        "measures": "Active and recovered fault hypotheses (SUSPECTED, CONFIRMED, RECOVERED), severity, confidence, rule/physics evidence, and recommended inspections.",
        "data_sources": ["/api/v1/flights/state (fault_diagnosis)"],
        "controllable": ["Track fault lifecycle progression via replay/seek"],
    },
    "predictive-analysis": {
        "page_id": "predictive-analysis",
        "title": "Predictive Analysis (Phase 9 Prognostics)",
        "phase": "ML Anomaly Inference & Empirical EHI Slope",
        "measures": "Isolation Forest anomaly probability, OLS EHI slope projection (EHI/min), time-to-advisory estimate, and explicit C-MAPSS turbofan domain separation.",
        "data_sources": ["/api/v1/flights/state (predictive_analysis)"],
        "controllable": ["Advance replay to track trajectory updates"],
    },
    "mission-reliability": {
        "page_id": "mission-reliability",
        "title": "Mission Reliability (Phase 10 Risk)",
        "phase": "Operational Risk, Power Margin & Fuel Reserve",
        "measures": "Provisional composite risk score, RTB/continue mission advisory, altitude power margin (kW), cumulative fuel consumption (L), and estimated endurance.",
        "data_sources": ["/api/v1/flights/state (mission_reliability)"],
        "controllable": ["Inspect risk contributors across mission profile"],
    },
    "historical-data": {
        "page_id": "historical-data",
        "title": "Historical Data (Audit Trail)",
        "phase": "Persistent SQLite Multi-Flight Event Log",
        "measures": "Chronological stream, fault, and flight archive records persisted across sessions.",
        "data_sources": ["/api/v1/flights/history"],
        "controllable": ["Filter logs by flight, module, or severity"],
    },
    "reports": {
        "page_id": "reports",
        "title": "Reports & Debrief (Export Engine)",
        "phase": "15-Section Reproducible Debrief Generator",
        "measures": "Structured post-flight engineering report summarizing provenance, sensor statistics, twin MAE/RMSE, fault events, reliability, and data limitations.",
        "data_sources": ["/api/v1/flights/{flight_id}/report", "/api/v1/flights/{flight_id}/report/export"],
        "controllable": ["Preview flight debrief summary", "Export PDF/CSV/Markdown/JSON"],
    },
    "settings": {
        "page_id": "settings",
        "title": "System Settings (TCDS Config)",
        "phase": "Certified Limits & Runtime Threshold Manager",
        "measures": "Manufacturer EASA TCDS E.200 specs vs calibrated GA/scenario limits, active model IDs, and configuration change audit history.",
        "data_sources": ["/api/v1/settings/configuration"],
        "controllable": ["Inspect active limits & change audit history (threshold edits guarded in UI)"],
    },
}


class ProjectContextService:
    """Authorized read adapter unifying live orchestrator state, catalog metadata, and limits."""

    def __init__(
        self,
        orchestrator=default_flight_orchestrator,
        repository=default_flight_repository,
        config_manager=default_config_manager,
        capability_registry=default_capability_registry,
    ) -> None:
        self.orchestrator = orchestrator
        self.repository = repository
        self.config_manager = config_manager
        self.capability_registry = capability_registry

    @staticmethod
    def resolve_operating_mode(state: Dict[str, Any]) -> str:
        if state.get("hardware_connected"):
            return "HARDWARE_LIVE"
        meta = state.get("flight_meta") or {}
        cat = str(meta.get("category", ""))
        if cat == "D_SIMULATED_REPLAY":
            return "SIMULATED_REPLAY"
        if cat == "A_ACTUAL_FLIGHT":
            return "RECORDED_REPLAY"
        return "UNKNOWN"

    def capture_observation(self, client_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Captures an authoritative live observation across backend services + client route."""
        cctx = client_context or {}
        state = self.orchestrator.get_state_snapshot()
        flight_id = state.get("flight_id") or "NONE"
        meta = state.get("flight_meta") or self.repository.get_flight_metadata(flight_id) or {}
        flights = self.repository.list_flights()
        flight_ids = [f["flight_id"] for f in flights]

        # Refresh capability surface dynamically so assistant always reflects current project state
        self.capability_registry.refresh(
            flight_ids=flight_ids,
            active_flight_meta=meta,
            active_state=state,
        )

        hist = self.orchestrator.get_historical_events(flight_id=flight_id, limit=8)
        cfg_full = self.config_manager.get_config()
        cfg_hist = self.config_manager.get_history(limit=5)
        current_page = str(cctx.get("current_page") or "overview")
        if current_page not in SCREEN_CATALOG:
            current_page = "overview"

        return {
            "flight_id": flight_id,
            "flight_meta": meta,
            "operating_mode": self.resolve_operating_mode(state),
            "source_banner": state.get("source_banner", "RECORDED FLIGHT DATA"),
            "hardware_connected": bool(state.get("hardware_connected", False)),
            "stream_status": state.get("stream_status", "IDLE"),
            "current_index": int(state.get("current_index", 0)),
            "total_records": int(state.get("total_records", 0)),
            "progress_pct": float(state.get("progress_pct", 0.0)),
            "current_timestamp_sec": float(state.get("current_timestamp_sec", 0.0)),
            "total_duration_sec": float(state.get("total_duration_sec", 0.0)),
            "speed_multiplier": float(state.get("speed_multiplier", 1.0)),
            "engine_profile": meta.get("engine_profile", "UNKNOWN"),
            "engine_or_aircraft": meta.get("engine_or_aircraft", "Unknown Airframe"),
            "dataset_source": meta.get("dataset_source", "Unknown Source"),
            "validation": state.get("validation") or meta.get("validation") or {},
            "live_channels": state.get("live_channels") or {},
            "rolling_history": state.get("rolling_history") or [],
            "digital_twin": state.get("digital_twin") or {},
            "engine_health": state.get("engine_health") or {},
            "fault_diagnosis": state.get("fault_diagnosis") or {},
            "predictive_analysis": state.get("predictive_analysis") or {},
            "mission_reliability": state.get("mission_reliability") or {},
            "recent_events": hist.get("events", []),
            "archived_flights": hist.get("archived_flights", []),
            "config": cfg_full,
            "config_history": cfg_hist,
            "all_flights": flights,
            "client_context": {
                "current_page": current_page,
                "selected_chart_channels": cctx.get("selected_chart_channels") or [],
                "client_flight_id": cctx.get("flight_id"),
            },
        }

    def get_sensor_evidence(self, channel: str, obs: Dict[str, Any]) -> Dict[str, Any]:
        live = obs.get("live_channels") or {}
        ch = live.get(channel)
        twin = obs.get("digital_twin") or {}
        twin_res = (twin.get("residuals_by_channel") or {}).get(channel)
        twin_z = (twin.get("z_scores_by_channel") or {}).get(channel)
        twin_comp = next((c for c in (twin.get("comparisons") or []) if c.get("channel") == channel), None)

        if not ch:
            return {
                "channel": channel,
                "present": False,
                "value": None,
                "unit": "",
                "validity": "UNAVAILABLE",
                "data_origin": "UNAVAILABLE",
                "timestamp_sec": obs["current_timestamp_sec"],
                "operating_mode": obs["operating_mode"],
                "flight_id": obs["flight_id"],
                "source": obs["dataset_source"],
                "bounds": {},
                "threshold_status": "UNAVAILABLE",
                "twin_expected": None,
                "twin_residual": None,
                "twin_z_score": None,
            }

        return {
            "channel": channel,
            "present": True,
            "display_name": ch.get("display_name", channel),
            "original_column": ch.get("original_column"),
            "value": ch.get("value"),
            "unit": ch.get("unit", ""),
            "raw_unit": ch.get("raw_unit", ""),
            "conversion_rule": ch.get("conversion_rule", ""),
            "validity": ch.get("validity", "UNAVAILABLE"),
            "data_origin": ch.get("data_origin", "UNAVAILABLE"),
            "min": ch.get("min"),
            "max": ch.get("max"),
            "avg": ch.get("avg"),
            "trend": ch.get("trend", "STABLE"),
            "threshold_status": ch.get("threshold_status", "NO_LIMIT_DEFINED"),
            "bounds": ch.get("bounds") or {},
            "timestamp_sec": obs["current_timestamp_sec"],
            "sample_index": obs["current_index"],
            "operating_mode": obs["operating_mode"],
            "flight_id": obs["flight_id"],
            "engine_profile": obs["engine_profile"],
            "source": obs["dataset_source"],
            "twin_expected": twin_comp.get("expected") if twin_comp else None,
            "twin_residual": twin_res,
            "twin_z_score": twin_z,
            "twin_model_validity": twin.get("model_validity"),
        }

    def check_sensor_limit(self, channel: str, obs: Dict[str, Any]) -> Dict[str, Any]:
        """Checks documented bounds for the channel and active engine profile strictly."""
        ev = self.get_sensor_evidence(channel, obs)
        runtime_bounds = dict(ev.get("bounds") or {})
        if not runtime_bounds:
            thresh = ((obs.get("config") or {}).get("thresholds") or {}).get(channel, {})
            runtime_bounds = dict(thresh.get(obs["engine_profile"], {}) or {})

        yaml_bounds = dict(
            ((self.repository.normalizer.canonical_defs.get(channel, {}).get("bounds") or {}).get(obs["engine_profile"], {}))
            or {}
        )
        # Preserve traceable YAML source & limits beneath any partial runtime override
        bounds = {**yaml_bounds, **runtime_bounds}
        if runtime_bounds and yaml_bounds and "source" not in runtime_bounds and yaml_bounds.get("source"):
            overridden = any(
                k in runtime_bounds and k in yaml_bounds and float(runtime_bounds[k]) != float(yaml_bounds[k])
                for k in ("warn_high", "crit_high", "warn_low", "crit_low", "min")
            )
            bounds["source"] = (
                f"Operator Runtime Config (base: {yaml_bounds['source']})"
                if overridden
                else yaml_bounds["source"]
            )

        val = ev.get("value")
        validity = ev.get("validity")

        limit_source = bounds.get("source")
        has_bound = any(k in bounds for k in ("warn_high", "crit_high", "warn_low", "crit_low", "min"))

        if validity in ("UNAVAILABLE", "STALE", "MISSING") or val is None:
            return {
                **ev,
                "can_determine": False,
                "within_limit": None,
                "limit_source": limit_source or "NONE",
                "reason": (
                    f"{ev.get('display_name', channel)} telemetry is currently {validity} on "
                    f"{obs['flight_id']} ({obs['engine_or_aircraft']})."
                ),
            }

        if not has_bound or not limit_source:
            return {
                **ev,
                "can_determine": False,
                "within_limit": None,
                "limit_source": "UNAVAILABLE_FOR_PROFILE",
                "bounds": bounds,
                "reason": (
                    f"No validated threshold with traceable source is registered for {ev.get('display_name', channel)} "
                    f"under active engine profile {obs['engine_profile']}."
                ),
            }

        violations: List[str] = []
        severity = "NOMINAL"
        if "crit_high" in bounds and val >= float(bounds["crit_high"]):
            violations.append(f">= crit_high ({bounds['crit_high']} {ev['unit']})")
            severity = "CRITICAL"
        elif "warn_high" in bounds and val >= float(bounds["warn_high"]):
            violations.append(f">= warn_high ({bounds['warn_high']} {ev['unit']})")
            severity = "WARNING"

        if "crit_low" in bounds and val <= float(bounds["crit_low"]):
            violations.append(f"<= crit_low ({bounds['crit_low']} {ev['unit']})")
            severity = "CRITICAL"
        elif "warn_low" in bounds and val <= float(bounds["warn_low"]):
            violations.append(f"<= warn_low ({bounds['warn_low']} {ev['unit']})")
            if severity == "NOMINAL":
                severity = "WARNING"

        if "min" in bounds and val < float(bounds["min"]):
            violations.append(f"< physical_min ({bounds['min']} {ev['unit']})")
            severity = "CRITICAL"

        return {
            **ev,
            "can_determine": True,
            "within_limit": len(violations) == 0,
            "evaluated_severity": severity,
            "violations": violations,
            "bounds": bounds,
            "limit_source": limit_source,
        }

    def get_sensor_quality_summary(self, obs: Dict[str, Any]) -> Dict[str, Any]:
        live = obs.get("live_channels") or {}
        measured: List[str] = []
        calculated: List[str] = []
        unavailable: List[str] = []
        warnings_list: List[str] = []
        for cname, ch in live.items():
            origin = ch.get("data_origin", "UNAVAILABLE")
            if origin == "UNAVAILABLE" or ch.get("validity") == "UNAVAILABLE":
                unavailable.append(cname)
            elif origin == "CALCULATED":
                calculated.append(cname)
            else:
                measured.append(cname)
            if ch.get("threshold_status") in ("WARNING", "CRITICAL"):
                warnings_list.append(f"{cname}:{ch.get('threshold_status')}")

        val_info = obs.get("validation") or {}
        return {
            "flight_id": obs["flight_id"],
            "operating_mode": obs["operating_mode"],
            "timestamp_sec": obs["current_timestamp_sec"],
            "measured_channels": measured,
            "calculated_channels": calculated,
            "unavailable_channels": unavailable,
            "measured_count": len(measured),
            "calculated_count": len(calculated),
            "unavailable_count": len(unavailable),
            "threshold_flags": warnings_list,
            "completeness_pct": obs["flight_meta"].get("completeness_pct"),
            "missing_value_pct": val_info.get("missing_value_pct"),
            "duplicate_timestamps_removed": val_info.get("duplicate_timestamps_removed"),
            "unit_consistency": val_info.get("unit_consistency"),
            "limitations": obs["flight_meta"].get("limitations", ""),
        }

    def get_recent_changes(self, obs: Dict[str, Any]) -> Dict[str, Any]:
        """Inspects rolling buffer deltas, recent stream/fault events, and config updates."""
        history = obs.get("rolling_history") or []
        deltas: Dict[str, Any] = {}
        if len(history) >= 2:
            prev = history[-2]
            curr = history[-1]
            dt = round(float(curr.get("timestamp_sec", 0.0)) - float(prev.get("timestamp_sec", 0.0)), 2)
            for key in ("ehi", "engine_speed_rpm", "cylinder_head_temperature_c", "exhaust_gas_temperature_c", "oil_pressure_bar", "oil_temperature_c", "fuel_flow_lph"):
                if isinstance(curr.get(key), (int, float)) and isinstance(prev.get(key), (int, float)):
                    diff = round(float(curr[key]) - float(prev[key]), 2)
                    if abs(diff) > 0:
                        deltas[key] = {"previous": prev[key], "current": curr[key], "delta": diff, "dt_sec": dt}
            # Also compare earliest vs latest in rolling window
            oldest = history[0]
            window_dt = round(float(curr.get("timestamp_sec", 0.0)) - float(oldest.get("timestamp_sec", 0.0)), 2)
        else:
            window_dt = 0.0

        return {
            "flight_id": obs["flight_id"],
            "timestamp_sec": obs["current_timestamp_sec"],
            "sample_index": obs["current_index"],
            "stream_status": obs["stream_status"],
            "step_deltas": deltas,
            "rolling_window_frames": len(history),
            "rolling_window_span_sec": window_dt,
            "recent_events": obs.get("recent_events", [])[:5],
            "recent_config_changes": obs.get("config_history", [])[:3],
        }

    def compare_with_baseline(
        self,
        obs: Dict[str, Any],
        baseline_flight_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Non-mutating comparison between active flight and paired nominal baseline."""
        active_id = obs["flight_id"]
        cat = str((obs.get("flight_meta") or {}).get("category", ""))
        chosen_baseline = baseline_flight_id or (
            "SIM-AE330-001" if cat == "D_SIMULATED_REPLAY" else "FLIGHT-001"
        )
        baseline_meta = self.repository.get_flight_metadata(chosen_baseline)
        if not baseline_meta:
            return {"comparable": False, "reason": f"Baseline '{chosen_baseline}' is not available in catalog."}

        if active_id == chosen_baseline:
            return {
                "comparable": True,
                "same_record": True,
                "active_flight_id": active_id,
                "baseline_flight_id": chosen_baseline,
                "basis": "Active flight IS the nominal baseline record.",
                "comparisons": [],
            }

        base_ds = self.repository.load_flight(chosen_baseline)
        # Match baseline index closely to active normalized progress or timestamp when feasible
        target_t = obs["current_timestamp_sec"]
        match_idx = 0
        if base_ds.timestamps_sec:
            match_idx = min(
                range(len(base_ds.timestamps_sec)),
                key=lambda i: abs(base_ds.timestamps_sec[i] - target_t),
            )
        base_rec = base_ds.records[match_idx] if base_ds.records else {}
        base_t = base_ds.timestamps_sec[match_idx] if base_ds.timestamps_sec else 0.0

        # Compute full-record mean statistics cleanly for shared channels
        key_channels = [
            "engine_speed_rpm",
            "cylinder_head_temperature_c",
            "exhaust_gas_temperature_c",
            "oil_pressure_bar",
            "oil_temperature_c",
            "fuel_flow_lph",
            "bus_voltage_v",
        ]
        comparisons: List[Dict[str, Any]] = []
        live = obs.get("live_channels") or {}
        for ch in key_channels:
            act_ch = live.get(ch)
            act_val = act_ch.get("value") if act_ch else None
            base_vals = [r.get(ch) for r in base_ds.records if r.get(ch) is not None and not math.isnan(float(r.get(ch)))]
            base_mean = round(sum(float(x) for x in base_vals) / len(base_vals), 2) if base_vals else None
            base_at_t = round(float(base_rec[ch]), 2) if base_rec.get(ch) is not None else None
            unit = (act_ch or {}).get("unit", "")
            if act_val is not None and base_at_t is not None:
                comparisons.append({
                    "channel": ch,
                    "display_name": (act_ch or {}).get("display_name", ch),
                    "unit": unit,
                    "active_value": round(float(act_val), 2),
                    "baseline_at_matched_t": base_at_t,
                    "delta_at_matched_t": round(float(act_val) - base_at_t, 2),
                    "baseline_flight_mean": base_mean,
                })

        return {
            "comparable": len(comparisons) > 0,
            "same_record": False,
            "active_flight_id": active_id,
            "active_title": obs["flight_meta"].get("title", active_id),
            "active_timestamp_sec": obs["current_timestamp_sec"],
            "active_mode": obs["operating_mode"],
            "baseline_flight_id": chosen_baseline,
            "baseline_title": baseline_meta.get("title", chosen_baseline),
            "baseline_matched_timestamp_sec": round(float(base_t), 2),
            "baseline_category": baseline_meta.get("category"),
            "basis": (
                f"Active frame T+{obs['current_timestamp_sec']:.1f}s of {active_id} vs "
                f"nearest timestamp T+{base_t:.1f}s & full-run mean of {chosen_baseline}"
            ),
            "comparisons": comparisons,
            "note": (
                "FLIGHT-005 (Electric CarbonZ UAV) lacks piston thermal/oil sensors, leaving zero overlapping piston channels."
                if len(comparisons) == 0
                else "Direct channel comparisons use aligned SI units."
            ),
        }


default_project_context = ProjectContextService()
