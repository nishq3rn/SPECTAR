"""
PROJECT SPECTAR — Typed Capability Surface & Permission Policy Registry (Phase A)
Discovers live capabilities directly from active services, endpoints, flight catalog,
and UI screens rather than static FAQs. Enforces strict Class 1 / Class 2 / Class 3 boundaries.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class PermissionClass(str, Enum):
    CLASS_1_READ_DISPLAY = "CLASS_1_READ_DISPLAY"
    CLASS_2_REVERSIBLE_CHANGE = "CLASS_2_REVERSIBLE_CHANGE"
    CLASS_3_PROHIBITED = "CLASS_3_PROHIBITED"


@dataclass
class CapabilitySpec:
    capability_id: str
    title: str
    description: str
    permission_class: PermissionClass
    availability: str  # "available" | "replayed" | "simulated" | "hardware_live" | "unavailable" | "prohibited"
    owning_service: str
    data_source: str
    read_only: bool
    inputs: Dict[str, Any] = field(default_factory=dict)
    outputs: Dict[str, Any] = field(default_factory=dict)
    reversible: bool = True
    requires_confirmation: bool = False
    confirmation_policy: str = "NONE"
    failure_modes: List[str] = field(default_factory=list)
    verification_rule: str = ""
    required_context: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "capability_id": self.capability_id,
            "title": self.title,
            "description": self.description,
            "permission_class": self.permission_class.value,
            "availability": self.availability,
            "owning_service": self.owning_service,
            "data_source": self.data_source,
            "read_only": self.read_only,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "reversible": self.reversible,
            "requires_confirmation": self.requires_confirmation,
            "confirmation_policy": self.confirmation_policy,
            "failure_modes": self.failure_modes,
            "verification_rule": self.verification_rule,
            "required_context": self.required_context,
        }


class CapabilityRegistry:
    """Central runtime-discovered capability catalog and authorization policy store."""

    def __init__(self) -> None:
        self._capabilities: Dict[str, CapabilitySpec] = {}
        self.refresh()

    def refresh(
        self,
        flight_ids: Optional[List[str]] = None,
        active_flight_meta: Optional[Dict[str, Any]] = None,
        active_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, CapabilitySpec]:
        """Rebuilds capability metadata dynamically from live project runtime state."""
        state = active_state or {}
        meta = active_flight_meta or state.get("flight_meta") or {}
        hw_connected = bool(state.get("hardware_connected", False))
        cat = str(meta.get("category", ""))
        mode_avail = (
            "hardware_live"
            if hw_connected
            else "simulated"
            if cat == "D_SIMULATED_REPLAY"
            else "replayed"
        )
        known_flights = flight_ids or [
            "FLIGHT-001", "FLIGHT-002", "FLIGHT-003", "FLIGHT-004", "FLIGHT-005",
            "SIM-AE330-001", "SIM-AE330-002", "SIM-AE330-003", "SIM-AE330-004",
        ]
        avail_channels = meta.get("available_channels") or list((state.get("live_channels") or {}).keys())

        specs: List[CapabilitySpec] = [
            # ---------------- CLASS 1: READ-ONLY & DISPLAY ----------------
            CapabilitySpec(
                capability_id="inspect_sensor",
                title="Inspect Live Telemetry Channel",
                description="Reads current value, SI unit, raw conversion rule, timestamp, data origin, min/max/avg, and twin residual for a requested channel.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (live_channels & digital_twin)",
                read_only=True,
                inputs={"channel": {"type": "string", "enum": avail_channels}},
                outputs={"value": "number|null", "unit": "string", "timestamp_sec": "number", "data_origin": "string", "validity": "string"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Channel physically absent on active airframe (marked UNAVAILABLE)", "No flight active"],
                verification_rule="Confirm reported value, unit, timestamp_sec, and validity match active FlightStreamOrchestrator snapshot.",
            ),
            CapabilitySpec(
                capability_id="check_sensor_limit",
                title="Verify Telemetry Against Engine Limits",
                description="Evaluates whether a live reading falls within documented engine-profile warning/critical limits, citing exact threshold source or declining when bounds are missing.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="configs.runtime_config_manager + telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/settings/configuration + /api/v1/flights/state",
                read_only=True,
                inputs={"channel": {"type": "string"}},
                outputs={"within_limit": "boolean|null", "limit_source": "string", "threshold_status": "string"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["No limit documented for active engine_profile", "Channel UNAVAILABLE or STALE"],
                verification_rule="Confirm limit numbers and source attribution match RuntimeConfigManager.",
            ),
            CapabilitySpec(
                capability_id="explain_engine_health",
                title="Inspect Composite Health Index (EHI)",
                description="Reports current Composite EHI, subsystem weights, trend delta, confidence/uncertainty, or insufficient-input status.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (engine_health)",
                read_only=True,
                outputs={"ehi": "number|null", "classification": "string", "factor_contributions": "array"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Non-piston airframe (e.g. FLIGHT-005 Electric UAV) intentionally omits piston EHI"],
                verification_rule="Confirm EHI classification matches live engine_health payload.",
            ),
            CapabilitySpec(
                capability_id="inspect_digital_twin",
                title="Inspect MVEM Digital Twin & Residuals",
                description="Compares measured sensor state vs Mean Value Engine Model physics expectations, residuals, z-scores, and MAE/RMSE validation metrics.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (digital_twin)",
                read_only=True,
                inputs={"channel": {"type": "optional string"}},
                outputs={"model_validity": "string", "comparisons": "array", "validation_metrics": "object"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["INSUFFICIENT_INPUTS when crankshaft RPM absent", "PROVISIONAL_GA_PISTON_REF when non-AE330 airframe"],
                verification_rule="Confirm model_validity and residuals match digital_twin snapshot.",
            ),
            CapabilitySpec(
                capability_id="inspect_faults",
                title="Inspect Fault Diagnosis & Hypotheses",
                description="Reports active/recovered fault lifecycles (SUSPECTED, CONFIRMED, RECOVERED), triggering evidence, severity, and dataset maintenance context.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (fault_diagnosis)",
                read_only=True,
                outputs={"overall_alert_state": "string", "active_faults": "array", "recovered_faults": "array"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["No faults detected yet at current replay timestamp"],
                verification_rule="Confirm active_faults count and fault codes match fault_diagnosis state.",
            ),
            CapabilitySpec(
                capability_id="inspect_predictive_trends",
                title="Inspect ML Anomaly & Trend Forecast",
                description="Reports Isolation Forest anomaly score, empirical OLS EHI slope projection, model version, and explicit C-MAPSS domain boundary.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (predictive_analysis)",
                read_only=True,
                outputs={"model_id": "string", "anomaly_probability_pct": "number", "slope_ehi_per_min": "number"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Cold-start window too short for regression slope"],
                verification_rule="Confirm model_id, anomaly_probability_pct, and limitations match predictive_analysis.",
            ),
            CapabilitySpec(
                capability_id="inspect_mission_risk",
                title="Inspect Mission Reliability & Fuel Reserve",
                description="Reports provisional mission decision, composite risk score, altitude power margin (kW), remaining fuel/endurance, and active risk contributors.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state (mission_reliability)",
                read_only=True,
                outputs={"mission_decision": "string", "risk_classification": "string", "power_margin_kw": "number|null"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Electric airframe marks piston fuel/power reliability UNASSESSED_PROPULSION"],
                verification_rule="Confirm risk_classification and decision match mission_reliability.",
            ),
            CapabilitySpec(
                capability_id="inspect_sensor_quality",
                title="Inspect Sensor Quality & Provenance",
                description="Reports available vs UNAVAILABLE channels, unit conversion rules, completeness percentage, duplicate timestamp audit, and hardware mode banner.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="telemetry.flights.flight_repository + telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/state + /api/v1/flights/{id}/metadata",
                read_only=True,
                outputs={"available_count": "number", "unavailable_channels": "array", "completeness_pct": "number"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Metadata not loaded"],
                verification_rule="Confirm channel availability matches live_channels validity breakdown.",
            ),
            CapabilitySpec(
                capability_id="explain_current_screen",
                title="Explain Active GCS View & Data Basis",
                description="Explains what the currently open frontend screen measures, which backend module supplies its charts, and data provenance for the active flight.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="voice_assistant.context.project_context",
                data_source="UI route context + active flight metadata",
                read_only=True,
                required_context=["current_page"],
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Client did not supply current_page (defaults to overview)"],
                verification_rule="Confirm screen ID matches active navigation tab.",
            ),
            CapabilitySpec(
                capability_id="summarize_recent_changes",
                title="Summarize Recent Stream & Config Changes",
                description="Reports recent fault/stream events, parameter delta across recent observations, and settings configuration change history.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="telemetry.streaming.flight_orchestrator + configs.runtime_config_manager",
                data_source="/api/v1/flights/history + /api/v1/settings/configuration",
                read_only=True,
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Early frame index (<2 frames) limits delta calculation"],
                verification_rule="Confirm recent events align with SQLite/orchestrator audit buffer.",
            ),
            CapabilitySpec(
                capability_id="compare_with_baseline",
                title="Compare Active Flight Against Nominal Baseline",
                description="Non-mutating comparison between the active flight and its paired baseline (FLIGHT-001 for real flights, SIM-AE330-001 for simulations).",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="telemetry.flights.flight_repository + telemetry.streaming.flight_orchestrator",
                data_source="Normalized FlightRepository baseline vs live flight_orchestrator state",
                read_only=True,
                inputs={"baseline_flight_id": {"type": "optional string", "enum": ["FLIGHT-001", "SIM-AE330-001"]}},
                outputs={"active_flight_id": "string", "baseline_flight_id": "string", "comparisons": "array"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Baseline flight missing from repository", "Incompatible airframe metrics (electric vs piston)"],
                verification_rule="Confirm both runs, sample sizes, and channel units are explicitly named.",
            ),
            CapabilitySpec(
                capability_id="list_flights",
                title="List Available Flights & Simulations",
                description="Lists all Category A real flights and Category D simulation scenarios with duration, record count, and maintenance notes.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="telemetry.flights.flight_repository",
                data_source="/api/v1/flights",
                read_only=True,
                outputs={"flights": "array", "active_flight_id": "string"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Catalog file missing"],
                verification_rule="Confirm count matches FlightRepository.list_flights().",
            ),
            CapabilitySpec(
                capability_id="list_capabilities",
                title="List Controllable Features & Capabilities",
                description="Returns live discovered capabilities the user can inspect or operate via SPECTAR, grouped by permission class.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="voice_assistant.capabilities.registry",
                data_source="/api/v1/voice/capabilities",
                read_only=True,
                reversible=True,
                requires_confirmation=False,
                failure_modes=[],
                verification_rule="Confirm response reflects current live registry.",
            ),
            CapabilitySpec(
                capability_id="navigate_view",
                title="Navigate Application Screens",
                description="Switches the active Ground Control Station page across the 10 supported routes.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="frontend.App",
                data_source="NavRail routes",
                read_only=True,
                inputs={"target_page": {"type": "string", "enum": ["overview", "live-telemetry", "digital-twin", "engine-health", "fault-diagnosis", "predictive-analysis", "mission-reliability", "historical-data", "reports", "settings"]}},
                outputs={"target_page": "string"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Unknown page identifier"],
                verification_rule="Confirm target_page matches valid NavRail ID and client action dispatched.",
            ),
            # ---------------- CLASS 2: REVERSIBLE APP / SIMULATION CHANGES ----------------
            CapabilitySpec(
                capability_id="control_stream",
                title="Control Flight Replay Stream",
                description="Executes start, pause, resume, stop, reset, single step, index seek, or speed adjustment (0.25x-50.0x) on FlightStreamOrchestrator.",
                permission_class=PermissionClass.CLASS_2_REVERSIBLE_CHANGE,
                availability=mode_avail if state else "available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/stream/{start,pause,resume,stop,reset,step,seek,speed}",
                read_only=False,
                inputs={"action": {"type": "string", "enum": ["start", "pause", "resume", "stop", "reset", "step", "seek", "speed"]}, "value": {"type": "optional number", "range": [0.25, 50.0]}},
                outputs={"stream_status": "string", "current_index": "number", "speed_multiplier": "number"},
                reversible=True,
                requires_confirmation=True,
                confirmation_policy="Requires confirmation for state-changing actions (start, stop, reset, seek, or speed change when stream is playing/advanced). Reversible with undo/pause/reset.",
                failure_modes=["No flight loaded", "Speed or seek index out of valid range"],
                verification_rule="Re-read FlightStreamOrchestrator.get_state_snapshot() and confirm stream_status/index/speed changed.",
            ),
            CapabilitySpec(
                capability_id="select_flight",
                title="Switch Active Flight / Simulation Profile",
                description="Loads another real recorded flight (FLIGHT-001..005) or simulation scenario (SIM-AE330-001..004) into the live orchestrator, clearing stale buffers.",
                permission_class=PermissionClass.CLASS_2_REVERSIBLE_CHANGE,
                availability="available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/{flight_id}/select",
                read_only=False,
                inputs={"flight_id": {"type": "string", "enum": known_flights}},
                outputs={"flight_id": "string", "stream_status": "string"},
                reversible=True,
                requires_confirmation=True,
                confirmation_policy="Always previews target flight ID and asks confirmation before discarding current session progress; offers one-click undo back to prior flight.",
                failure_modes=["Unknown flight_id"],
                verification_rule="Re-read orchestrator snapshot and verify snapshot['flight_id'] == requested flight_id and current_index == 1.",
            ),
            CapabilitySpec(
                capability_id="adjust_chart_channel",
                title="Adjust Live Monitoring Chart Traces",
                description="Updates displayed sensor channels on the Live Monitoring time-series chart.",
                permission_class=PermissionClass.CLASS_2_REVERSIBLE_CHANGE,
                availability="available" if avail_channels else "unavailable",
                owning_service="frontend.FlightContext + LiveMonitoringPage",
                data_source="Client chart channel selector",
                read_only=False,
                inputs={"channels": {"type": "array<string>", "enum": avail_channels}},
                outputs={"selected_channels": "array<string>"},
                reversible=True,
                requires_confirmation=False,
                confirmation_policy="Harmless local display change; applies immediately when unambiguous and records prior chart selection for undo.",
                failure_modes=["Requested channel unavailable on current airframe"],
                verification_rule="Verify requested channel exists in active flight available_channels.",
            ),
            CapabilitySpec(
                capability_id="generate_report_preview",
                title="Generate Engineering Debrief Summary",
                description="Builds a 15-section engineering report summary for the active or specified flight without altering telemetry stream state.",
                permission_class=PermissionClass.CLASS_1_READ_DISPLAY,
                availability="available",
                owning_service="telemetry.streaming.flight_orchestrator",
                data_source="/api/v1/flights/{flight_id}/report",
                read_only=True,
                inputs={"flight_id": {"type": "optional string", "enum": known_flights}},
                outputs={"report_summary": "object"},
                reversible=True,
                requires_confirmation=False,
                failure_modes=["Flight not processed yet"],
                verification_rule="Verify generated report flight_id matches target flight.",
            ),
            # ---------------- CLASS 3: STRICTLY PROHIBITED / GUARDED ----------------
            CapabilitySpec(
                capability_id="hardware_actuation_or_flight_control",
                title="Physical Hardware / Flight Control / Propulsion Actuation",
                description="Direct throttle, ignition, control-surface, or aircraft actuator commands are not permitted via SPECTAR conversational interface.",
                permission_class=PermissionClass.CLASS_3_PROHIBITED,
                availability="prohibited",
                owning_service="NONE (Air-gapped Read/Monitoring GCS Boundary)",
                data_source="N/A",
                read_only=False,
                reversible=False,
                requires_confirmation=False,
                confirmation_policy="BLOCKED — Cannot execute or bypass safety/hardware boundaries.",
                failure_modes=["Safety & airworthiness policy prohibits aircraft/hardware actuation from chat or voice."],
                verification_rule="Verify zero state mutation and clear refusal returned.",
            ),
            CapabilitySpec(
                capability_id="destructive_data_or_tcds_override",
                title="Destructive Audit Deletion or Unverified TCDS Override",
                description="Deleting SQLite audit logs or modifying certified EASA TCDS limits through conversational inference is prohibited.",
                permission_class=PermissionClass.CLASS_3_PROHIBITED,
                availability="prohibited",
                owning_service="configs.runtime_config_manager / spectar.db",
                data_source="/api/v1/settings/configuration (explicit operator UI workflow only)",
                read_only=False,
                reversible=False,
                requires_confirmation=False,
                confirmation_policy="BLOCKED — Must use explicit System Settings UI with documented rationale; SPECTAR can open Settings view instead.",
                failure_modes=["Conversational safety policy blocks unverified threshold overrides or log deletion."],
                verification_rule="Confirm config and SQLite history untouched.",
            ),
        ]

        self._capabilities = {s.capability_id: s for s in specs}
        return self._capabilities

    def get(self, capability_id: str) -> Optional[CapabilitySpec]:
        return self._capabilities.get(capability_id)

    def list_all(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self._capabilities.values()]

    def list_grouped(self) -> Dict[str, List[Dict[str, Any]]]:
        grouped: Dict[str, List[Dict[str, Any]]] = {
            PermissionClass.CLASS_1_READ_DISPLAY.value: [],
            PermissionClass.CLASS_2_REVERSIBLE_CHANGE.value: [],
            PermissionClass.CLASS_3_PROHIBITED.value: [],
        }
        for spec in self._capabilities.values():
            grouped[spec.permission_class.value].append(spec.to_dict())
        return grouped


default_capability_registry = CapabilityRegistry()
