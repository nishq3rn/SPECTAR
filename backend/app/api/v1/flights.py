"""
PROJECT SPECTAR — Unified Flight Telemetry, Streaming, Reporting & WebSocket API (v1)
Provides single-source-of-truth flight selection, normalized streaming control,
multi-flight audit history, reproducible 15-section engineering reports (PDF/CSV/MD/JSON),
and live WebSocket broadcast.
"""

import io
import json
from typing import Any, Dict, Optional
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from telemetry.flights.flight_repository import default_flight_repository
from telemetry.streaming.flight_orchestrator import default_flight_orchestrator

router = APIRouter(prefix="/flights", tags=["Flights & Unified Telemetry"])


class StreamControlSpeed(BaseModel):
    speed_multiplier: float = Field(..., ge=0.25, le=50.0)


class StreamSeekPayload(BaseModel):
    index: int = Field(..., ge=0)


class StreamStartPayload(BaseModel):
    speed_multiplier: Optional[float] = Field(None, ge=0.25, le=50.0)


class HardwareIngestPayload(BaseModel):
    timestamp_sec: float = Field(...)
    engine_id: str = Field(default="HARDWARE_LIVE")
    payload: Dict[str, Any]


@router.get("")
async def list_available_flights(
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    engine_profile: Optional[str] = Query(None),
):
    """Lists all available recorded and simulation flight profiles with provenance taxonomy."""
    flights = default_flight_repository.list_flights(
        search=search, category=category, engine_profile=engine_profile
    )
    return {
        "total_count": len(flights),
        "active_flight_id": default_flight_orchestrator.active_flight_id,
        "dataset_classification": default_flight_repository.get_dataset_classification(),
        "flights": [default_flight_repository.get_flight_metadata(f["flight_id"]) for f in flights],
    }


@router.get("/state")
async def get_unified_flight_state():
    """Single source of truth state vector across all 10 SPECTAR modules."""
    return default_flight_orchestrator.get_state_snapshot()


@router.get("/history")
async def get_audit_trail_history(
    flight_id: Optional[str] = Query(None),
    module: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    limit: int = Query(150, ge=1, le=500),
):
    """Retrieves persistent multi-flight event history & completed session summaries."""
    return default_flight_orchestrator.get_historical_events(
        flight_id=flight_id,
        module=module,
        severity=severity,
        event_type=event_type,
        limit=limit,
    )


@router.get("/{flight_id}/metadata")
async def get_flight_metadata(flight_id: str):
    """Inspects detailed dataset provenance, channels, validation summary, and caveats before load."""
    meta = default_flight_repository.get_flight_metadata(flight_id)
    if not meta:
        raise HTTPException(status_code=404, detail=f"Flight '{flight_id}' not found.")
    return meta


@router.post("/{flight_id}/select")
async def select_active_flight(flight_id: str):
    """Switches global flight context, clears stale previous buffers, and initializes new flight."""
    try:
        state = default_flight_orchestrator.select_flight(flight_id, auto_step_first=True)
        await default_flight_orchestrator._broadcast_state()
        return state
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Flight '{flight_id}' not found.")


@router.post("/stream/start")
async def start_flight_stream(req: Optional[StreamStartPayload] = None):
    spd = req.speed_multiplier if req else None
    try:
        state = default_flight_orchestrator.start(speed_multiplier=spd)
        await default_flight_orchestrator._broadcast_state()
        return state
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stream/pause")
async def pause_flight_stream():
    state = default_flight_orchestrator.pause()
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/stream/resume")
async def resume_flight_stream():
    state = default_flight_orchestrator.resume()
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/stream/stop")
async def stop_flight_stream():
    state = default_flight_orchestrator.stop()
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/stream/reset")
async def reset_flight_stream():
    state = default_flight_orchestrator.reset(auto_step=True)
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/stream/step")
async def step_flight_stream():
    state = default_flight_orchestrator.step(run_ml=True)
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/stream/seek")
async def seek_flight_stream(req: StreamSeekPayload):
    try:
        state = default_flight_orchestrator.seek(req.index)
        await default_flight_orchestrator._broadcast_state()
        return state
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/stream/speed")
async def set_flight_stream_speed(req: StreamControlSpeed):
    state = default_flight_orchestrator.set_speed(req.speed_multiplier)
    await default_flight_orchestrator._broadcast_state()
    return state


@router.post("/hardware/ingest")
async def ingest_external_hardware_packet(req: HardwareIngestPayload):
    """Hardware integration port bypassing replay adapter into identical intelligence pipeline."""
    state = default_flight_orchestrator.ingest_hardware_frame(
        payload=req.payload, timestamp_sec=req.timestamp_sec, engine_id=req.engine_id
    )
    await default_flight_orchestrator._broadcast_state()
    return state


@router.get("/{flight_id}/report")
async def get_flight_report(flight_id: str):
    """Generates reproducible 15-section aerospace engineering debrief report from real session results."""
    rep = default_flight_orchestrator.build_flight_report(flight_id)
    if "error" in rep:
        raise HTTPException(status_code=404, detail=rep["error"])
    return rep


@router.get("/{flight_id}/report/export")
async def export_flight_report(
    flight_id: str,
    format: str = Query("pdf", pattern="^(pdf|csv|markdown|json)$"),
):
    """Exports actual processed flight data and intelligence report as PDF, CSV, Markdown, or JSON."""
    rep = default_flight_orchestrator.build_flight_report(flight_id)
    if "error" in rep:
        raise HTTPException(status_code=404, detail=rep["error"])

    if format == "json":
        content = json.dumps(rep, indent=2).encode("utf-8")
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="SPECTAR_{flight_id}_report.json"'},
        )

    if format == "markdown":
        lines = [
            f"# PROJECT SPECTAR — FLIGHT ENGINEERING DEBRIEF ({flight_id})",
            f"**Generated:** {rep.get('generated_at_utc')}",
            f"**Title:** {rep['1_flight_identification'].get('title')}",
            f"**Provenance:** {rep['2_dataset_provenance'].get('category')} — {rep['2_dataset_provenance'].get('dataset_source')}",
            f"**Replay Notice:** {rep['2_dataset_provenance'].get('replay_mode_notice')}",
            "",
            "## Summary Metrics",
            f"- **Frames Processed:** {rep['3_flight_duration'].get('frames_processed')} ({rep['3_flight_duration'].get('processed_duration_sec')}s)",
            f"- **Engine Health Index:** {rep['6_engine_health_index'].get('ehi')} ({rep['6_engine_health_index'].get('classification')})",
            f"- **Digital Twin Validity:** {rep['8_digital_twin_comparisons'].get('model_validity')}",
            f"- **Mission Risk:** {rep['11_mission_reliability_assessment'].get('risk_classification')} — {rep['11_mission_reliability_assessment'].get('mission_decision')}",
            "",
            "## Fault Diagnosis Events",
        ]
        for flt in rep.get("9_fault_diagnosis_events", []):
            lines.append(f"- **{flt['fault_name']}** [{flt['severity']} / {flt['lifecycle_state']}] @ T+{flt['first_detected_t']}s (Conf: {flt['confidence']}): {flt['explanation']}")
        if not rep.get("9_fault_diagnosis_events"):
            lines.append("- Zero fault events recorded.")
        lines.extend(["", "## Engineering Limitations", f"- {rep['14_data_quality_limitations'].get('limitations')}"])
        content = "\n".join(lines).encode("utf-8")
        return Response(
            content=content,
            media_type="text/markdown",
            headers={"Content-Disposition": f'attachment; filename="SPECTAR_{flight_id}_report.md"'},
        )

    if format == "csv":
        ds = default_flight_repository.load_flight(flight_id)
        import pandas as pd
        rows = []
        end_idx = default_flight_orchestrator.current_index if flight_id == default_flight_orchestrator.active_flight_id else len(ds.records)
        for i in range(end_idx):
            r = dict(ds.records[i])
            r["timestamp_sec"] = ds.timestamps_sec[i]
            rows.append(r)
        df_csv = pd.DataFrame(rows)
        buf = io.StringIO()
        df_csv.to_csv(buf, index=False)
        return Response(
            content=buf.getvalue().encode("utf-8"),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="SPECTAR_{flight_id}_normalized_telemetry.csv"'},
        )

    # Binary PDF via reportlab
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    w, h = letter
    y = h - 50

    def draw_line(text: str, bold: bool = False, size: int = 9):
        nonlocal y
        if y < 55:
            c.showPage()
            y = h - 50
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(45, y, str(text)[:105])
        y -= (size + 5)

    draw_line(f"PROJECT SPECTAR — AEROSPACE FLIGHT ENGINEERING DEBRIEF ({flight_id})", bold=True, size=13)
    draw_line(f"Generated UTC: {rep.get('generated_at_utc')}", size=8)
    draw_line(f"Notice: {rep['2_dataset_provenance'].get('replay_mode_notice')}", bold=True, size=9)
    y -= 6

    sections = [
        ("1. Flight Identification", f"ID: {flight_id} | Engine/Airframe: {rep['1_flight_identification'].get('aircraft_or_engine')}"),
        ("2. Dataset Provenance", f"Category: {rep['2_dataset_provenance'].get('category')} | Maint Label: {rep['2_dataset_provenance'].get('maintenance_label')}"),
        ("3. Flight Duration", f"Processed: {rep['3_flight_duration'].get('processed_duration_sec')}s / {rep['3_flight_duration'].get('total_dataset_duration_sec')}s ({rep['3_flight_duration'].get('frames_processed')})"),
        ("6. Engine Health Index", f"EHI: {rep['6_engine_health_index'].get('ehi')} | Class: {rep['6_engine_health_index'].get('classification')} | Conf: {rep['6_engine_health_index'].get('confidence')}"),
        ("8. Digital Twin Validity", f"Status: {rep['8_digital_twin_comparisons'].get('model_validity')} | Metrics: {rep['8_digital_twin_comparisons'].get('validation_metrics')}"),
        ("11. Mission Reliability", f"Risk: {rep['11_mission_reliability_assessment'].get('risk_classification')} | Decision: {rep['11_mission_reliability_assessment'].get('mission_decision')} | Fuel Consumed: {rep['11_mission_reliability_assessment'].get('total_fuel_consumed_l')} L"),
    ]
    for title, val in sections:
        draw_line(title, bold=True, size=10)
        draw_line(f"  {val}", size=9)

    draw_line("5. Measured Sensor Statistics Summary", bold=True, size=10)
    for cname, st in list(rep.get("5_sensor_statistics", {}).items())[:14]:
        draw_line(f"  {cname}: min={st.get('min')} max={st.get('max')} avg={st.get('avg')} {st.get('unit')} [{st.get('validity')}]", size=8)

    draw_line("9. Fault Diagnosis Events", bold=True, size=10)
    faults = rep.get("9_fault_diagnosis_events", [])
    if not faults:
        draw_line("  Zero fault hypotheses activated during processed interval.", size=9)
    else:
        for flt in faults:
            draw_line(f"  [{flt['severity']}/{flt['lifecycle_state']}] {flt['fault_name']} @ T+{flt['first_detected_t']}s (conf={flt['confidence']})", size=9)

    draw_line("14. Limitations & Validation Caveats", bold=True, size=10)
    draw_line(f"  {rep['14_data_quality_limitations'].get('limitations')}", size=8)

    c.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="SPECTAR_{flight_id}_report.pdf"'},
    )


@router.websocket("/ws")
async def flight_stream_websocket(websocket: WebSocket):
    """Low-latency bidirectional WebSocket pushing synchronized multi-module flight frames."""
    await websocket.accept()
    q = default_flight_orchestrator.subscribe()
    try:
        # Send immediate current snapshot upon connect
        await websocket.send_json(default_flight_orchestrator.get_state_snapshot())
        while True:
            state = await q.get()
            if state is None:
                break
            await websocket.send_json(state)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        default_flight_orchestrator.unsubscribe(q)
