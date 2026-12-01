"""
PROJECT SPECTAR - Grounded Aerospace Response Synthesizer (Phase C)
Formats verified live measurements, traceable engine limits, provenance tags,
uncertainty bounds, model versions, and honest safety disclaimers.
"""

from __future__ import annotations

from typing import Any, Dict, List


class ResponseGenerator:
    """Synthesizes concise, honest, provenance-grounded responses from live backend evidence."""

    UNIT_LABELS = {
        "engine_speed_rpm": "RPM",
        "manifold_pressure_bar": "bar",
        "cylinder_head_temperature_c": "°C",
        "cht_1_c": "°C",
        "cht_2_c": "°C",
        "cht_3_c": "°C",
        "cht_4_c": "°C",
        "exhaust_gas_temperature_c": "°C",
        "egt_1_c": "°C",
        "egt_2_c": "°C",
        "egt_3_c": "°C",
        "egt_4_c": "°C",
        "oil_pressure_bar": "bar",
        "oil_temperature_c": "°C",
        "coolant_temperature_c": "°C",
        "fuel_flow_lph": "L/h",
        "bus_voltage_v": "V",
        "vibration_g": "g",
        "altitude_m": "m",
        "indicated_airspeed_mps": "m/s",
        "ambient_temperature_c": "°C",
    }

    CHANNEL_FRIENDLY_NAMES = {
        "engine_speed_rpm": "crankshaft speed",
        "manifold_pressure_bar": "manifold pressure",
        "cylinder_head_temperature_c": "cylinder head temperature",
        "cht_1_c": "cylinder #1 CHT",
        "cht_2_c": "cylinder #2 CHT",
        "cht_3_c": "cylinder #3 CHT",
        "cht_4_c": "cylinder #4 CHT",
        "exhaust_gas_temperature_c": "exhaust gas temperature",
        "egt_1_c": "cylinder #1 EGT",
        "egt_2_c": "cylinder #2 EGT",
        "egt_3_c": "cylinder #3 EGT",
        "egt_4_c": "cylinder #4 EGT",
        "oil_pressure_bar": "oil pressure",
        "oil_temperature_c": "oil temperature",
        "coolant_temperature_c": "coolant temperature",
        "fuel_flow_lph": "fuel flow",
        "bus_voltage_v": "bus voltage",
        "vibration_g": "engine vibration / acceleration norm",
        "altitude_m": "altitude",
        "indicated_airspeed_mps": "indicated airspeed",
        "ambient_temperature_c": "ambient air temperature",
    }

    @classmethod
    def _unit(cls, channel: str, ev: Dict[str, Any]) -> str:
        raw_u = ev.get("unit") or ""
        return cls.UNIT_LABELS.get(channel, raw_u)

    @classmethod
    def generate_sensor_response(cls, channel: str, ev: Dict[str, Any]) -> str:
        name = ev.get("display_name") or cls.CHANNEL_FRIENDLY_NAMES.get(channel, channel)
        mode = ev.get("operating_mode", "REPLAY")
        fid = ev.get("flight_id", "NONE")
        t_sec = ev.get("timestamp_sec", 0.0)
        val = ev.get("value")

        if not ev.get("present") or val is None or ev.get("validity") == "UNAVAILABLE":
            return (
                f"{name} ({channel}) is currently UNAVAILABLE on {fid} ({mode}, T+{t_sec:.1f}s); "
                f"this airframe dataset does not provide a valid reading and no synthetic value is substituted."
            )

        unit = cls._unit(channel, ev)
        origin = ev.get("data_origin", "MEASURED")
        validity = ev.get("validity", "VALID")
        raw_col = ev.get("original_column")
        src_note = f"column '{raw_col}'" if raw_col else ev.get("source", "")
        z = ev.get("twin_z_score")
        twin_exp = ev.get("twin_expected")

        twin_phrase = ""
        if twin_exp is not None and z is not None:
            twin_phrase = f" Digital Twin expectation is {twin_exp:.2f} {unit} (residual Z={z:+.2f}σ)."

        return (
            f"Current {name} is {val:.2f} {unit} on {fid} ({mode}, frame #{ev.get('sample_index', 0)}, "
            f"T+{t_sec:.1f}s, {origin}/{validity} from {src_note}). "
            f"Threshold status: {ev.get('threshold_status', 'NOMINAL')}.{twin_phrase}"
        )

    @classmethod
    def generate_limit_check_response(cls, channel: str, chk: Dict[str, Any]) -> str:
        name = chk.get("display_name") or cls.CHANNEL_FRIENDLY_NAMES.get(channel, channel)
        fid = chk.get("flight_id", "NONE")
        profile = chk.get("engine_profile", "UNKNOWN")
        t_sec = chk.get("timestamp_sec", 0.0)
        mode = chk.get("operating_mode", "REPLAY")

        if not chk.get("can_determine"):
            return (
                f"Cannot safely determine limit compliance for {name} on {fid} ({profile}, T+{t_sec:.1f}s): "
                f"{chk.get('reason', 'Required reading or traceable threshold source is unavailable.')}"
            )

        val = chk["value"]
        unit = cls._unit(channel, chk)
        bounds = chk.get("bounds", {})
        limit_parts = []
        if "warn_low" in bounds:
            limit_parts.append(f"warn_low={bounds['warn_low']} {unit}")
        if "crit_low" in bounds:
            limit_parts.append(f"crit_low={bounds['crit_low']} {unit}")
        if "warn_high" in bounds:
            limit_parts.append(f"warn_high={bounds['warn_high']} {unit}")
        if "crit_high" in bounds:
            limit_parts.append(f"crit_high={bounds['crit_high']} {unit}")
        limit_str = ", ".join(limit_parts)

        if chk["within_limit"]:
            verdict = f"{name} is {val:.2f} {unit}, which is within documented limits ({limit_str})"
        else:
            verdict = f"Alert: {name} is {val:.2f} {unit}, violating documented limits ({'; '.join(chk['violations'])}; bounds: {limit_str})"

        return (
            f"{verdict} for {profile} on {fid} ({mode}, T+{t_sec:.1f}s), "
            f"traceable to '{chk.get('limit_source')}'. Note: threshold compliance is software monitoring only, not airworthiness clearance."
        )

    @staticmethod
    def generate_engine_status_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        mode = data.get("operating_mode", "REPLAY")
        t_sec = data.get("timestamp_sec", 0.0)
        ehi = data.get("composite_ehi")
        cat = data.get("health_category", "UNAVAILABLE")
        if ehi is None:
            return (
                f"On {fid} ({data.get('engine_or_aircraft')}, {mode}, T+{t_sec:.1f}s), "
                f"Composite EHI is omitted ({cat}): {data.get('note') or 'required piston sensors absent'}."
            )
        conf = float(data.get("confidence", 0.0)) * 100.0
        unc = float(data.get("uncertainty_margin", 0.0))
        return (
            f"On {fid} ({data.get('engine_profile')}, {mode}, T+{t_sec:.1f}s), Engine Health classification is {cat} "
            f"with a Composite EHI of {ehi:.1f}/100 (±{unc:.1f} uncertainty, {conf:.0f}% evidence confidence, trend: {data.get('trend')})."
        )

    @staticmethod
    def generate_digital_twin_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        t_sec = data.get("timestamp_sec", 0.0)
        validity = data.get("model_validity", "UNKNOWN")
        vm = data.get("validation_metrics") or {}
        if validity == "INSUFFICIENT_INPUTS":
            return (
                f"Digital Twin on {fid} (T+{t_sec:.1f}s, {data.get('operating_mode')}) is gated as INSUFFICIENT_INPUTS: "
                f"{data.get('validity_reason', 'Missing primary propulsion speed/thermal inputs.')}"
            )
        comps = data.get("comparisons") or []
        top = ", ".join(
            f"{c.get('channel')}: meas={c.get('measured')} vs exp={c.get('expected')} ({c.get('z_score'):+.1f}σ)"
            for c in comps[:3]
            if c.get("measured") is not None and c.get("expected") is not None and c.get("z_score") is not None
        )
        mae = vm.get("cht_mae_c")
        mae_note = f" CHT MAE={mae:.2f}°C." if isinstance(mae, (int, float)) else ""
        return (
            f"Digital Twin ({validity}) on {fid} ({data.get('operating_mode')}, T+{t_sec:.1f}s, regime {data.get('operating_state')}): "
            f"{top or data.get('validity_reason', 'Model synchronized.')}.{mae_note}"
        )

    @staticmethod
    def generate_fault_diagnosis_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        t_sec = data.get("timestamp_sec", 0.0)
        mode = data.get("operating_mode", "REPLAY")
        count = data.get("active_hypotheses_count", 0)
        rec = data.get("recovered_faults") or []
        maint = data.get("dataset_maintenance_context")
        maint_note = f" Dataset maintenance note: '{maint}'." if maint else ""

        if count == 0:
            rec_note = f" {len(rec)} prior fault(s) recovered earlier in session." if rec else ""
            return f"Zero active faults detected on {fid} ({mode}, T+{t_sec:.1f}s); alert state is {data.get('overall_alert_state', 'NORMAL')}.{rec_note}{maint_note}"

        hyps = data.get("hypotheses", [])
        top = hyps[0]
        ev_str = "; ".join(top.get("supporting_evidence", [])[:2])
        return (
            f"{count} active fault(s) on {fid} ({mode}, T+{t_sec:.1f}s): top finding is {top.get('fault_name')} "
            f"[{top.get('severity')} / {top.get('lifecycle_state')}] at {float(top.get('confidence', 0.0))*100:.0f}% confidence. "
            f"Evidence: {ev_str or top.get('explanation', '')}.{maint_note}"
        )

    @staticmethod
    def generate_mission_risk_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        t_sec = data.get("timestamp_sec", 0.0)
        mode = data.get("operating_mode", "REPLAY")
        if data.get("overall_status") == "INSUFFICIENT_PROPULSION_DATA":
            return (
                f"Mission propulsion risk on {fid} ({mode}, T+{t_sec:.1f}s) is UNASSESSED_PROPULSION: "
                f"{data.get('recommendation', 'Electric UAV airframe lacks piston fuel/torque telemetry.')}"
            )
        contribs = ", ".join(f"{c['name']} ({c['severity']})" for c in (data.get("contributors") or [])[:3]) or "None"
        pm = data.get("power_margin_kw")
        rem = data.get("remaining_fuel_l")
        end = data.get("endurance_hours")
        return (
            f"Provisional mission decision on {fid} ({mode}, T+{t_sec:.1f}s, {data.get('estimate_basis')}): "
            f"{data.get('overall_status')} (Risk {data.get('risk_classification')}, score {data.get('composite_risk_score')}/100). "
            f"Power margin: {pm} kW; remaining fuel: {rem} L ({end} h est. endurance). Contributors: {contribs}."
        )

    @staticmethod
    def generate_sensor_quality_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        unavail = data.get("unavailable_channels") or []
        unavail_str = f" Unavailable channels: {', '.join(unavail[:6])}{'...' if len(unavail) > 6 else ''}." if unavail else " Zero unavailable channels."
        return (
            f"Sensor quality on {fid} ({data.get('operating_mode')}, T+{data.get('timestamp_sec', 0.0):.1f}s): "
            f"{data.get('measured_count', 0)} measured, {data.get('calculated_count', 0)} calculated, {data.get('unavailable_count', 0)} UNAVAILABLE "
            f"(dataset completeness {data.get('completeness_pct', 0)}%).{unavail_str}"
        )

    @staticmethod
    def generate_predictive_response(data: Dict[str, Any]) -> str:
        fid = data.get("flight_id", "NONE")
        t_sec = data.get("timestamp_sec", 0.0)
        model_id = data.get("model_id") or "Rule/OLS Estimator"
        ver = data.get("model_version") or "1.0"
        prob = data.get("anomaly_probability_pct")
        slope = data.get("slope_ehi_per_min")
        note = data.get("rul_scientific_note") or "C-MAPSS turbofan RUL is excluded from aero-piston prognostics."
        lim = data.get("limitations") or ""
        return (
            f"Predictive analysis on {fid} ({data.get('operating_mode')}, T+{t_sec:.1f}s) using {model_id} v{ver} "
            f"[{data.get('input_quality_status', 'UNVERIFIED')}]: anomaly likelihood {prob if prob is not None else 'N/A'}%, "
            f"EHI empirical slope {slope if slope is not None else 'N/A'} EHI/min over {data.get('horizon_minutes', 30)} min horizon. "
            f"Scope limit: {note} {lim}".strip()
        )


default_response_generator = ResponseGenerator()
