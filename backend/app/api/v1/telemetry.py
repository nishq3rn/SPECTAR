"""
PROJECT SPECTAR - Telemetry API Endpoints (v1)
Provides REST endpoints for telemetry ingestion, latest twin state, history, sensor registry, and stream status.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
import time
import os
import yaml

from telemetry.ingestion.ingestion_service import IngestionService
from telemetry.ingestion.message_parser import TelemetryMessage
from telemetry.twin_integration.twin_update_service import TwinUpdateService
from telemetry.streaming.message_queue import BoundedMessageQueue
from telemetry.streaming.stream_processor import StreamProcessor
from telemetry.storage.telemetry_repository import TelemetryRepository
from telemetry.storage.state_history_repository import StateHistoryRepository
from telemetry.storage.event_repository import EventRepository
from telemetry.sources.live_source_interface import MockLiveSourceGateway

router = APIRouter(prefix="/telemetry", tags=["telemetry"])

# Global singleton pipeline components
_ingestion_service = IngestionService()
_twin_update_service = TwinUpdateService()
_message_queue = BoundedMessageQueue(capacity=2000)
_stream_processor = StreamProcessor(
    queue=_message_queue,
    on_message_callback=_twin_update_service.update_from_message,
)
_telemetry_repo = TelemetryRepository()
_history_repo = StateHistoryRepository()
_event_repo = EventRepository()
_live_gateway = MockLiveSourceGateway()


class IngestionRequest(BaseModel):
    message_id: Optional[str] = None
    source_id: str = "REST_API_CLIENT"
    source_mode: str = Field(default="live", description="'recorded', 'simulated', or 'live'")
    timestamp: float = Field(default_factory=time.time)
    engine_id: str = "AE330_UAV_001"
    sequence_number: Optional[int] = None
    payload: Dict[str, Any]
    provenance_metadata: Optional[Dict[str, Any]] = None


@router.post("/ingest")
async def ingest_telemetry(packet: IngestionRequest):
    """
    Ingests a single raw or normalized telemetry measurement datagram.
    Processes schema validation, sensor mapping, physical limits, and twin state update.
    """
    raw_dict = packet.model_dump()
    result = _ingestion_service.process_raw_dict(raw_dict)

    if not result.success or not result.message:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Telemetry validation failed",
                "errors": result.errors,
                "warnings": result.warnings,
            },
        )

    # Enqueue and update twin state
    _message_queue.put(result.message)
    twin_res = _twin_update_service.update_from_message(result.message)

    # Persist observation
    try:
        _telemetry_repo.save_message(result.message)
    except Exception:
        pass  # Non-blocking for high-throughput ingestion

    # Get latest twin snapshot summary
    snapshot = _twin_update_service.get_latest_snapshot()

    return {
        "status": "success",
        "message_id": result.message.message_id,
        "timestamp": result.message.timestamp,
        "source_mode": packet.source_mode,
        "warnings": result.warnings,
        "twin_updated": twin_res.success,
        "health_index": twin_res.health_index,
    }


@router.get("/latest")
async def get_latest_twin_state():
    """
    Returns the latest updated digital-twin state snapshot, innovation residuals, and health index.
    """
    snapshot = _twin_update_service.get_latest_snapshot()
    if not snapshot:
        # Return initial nominal state
        return {
            "status": "nominal_idle",
            "message": "No telemetry processed yet; returning nominal baseline.",
            "health_index": 1.0,
            "state_version": 0,
            "timestamp": time.time(),
            "source_mode": "none",
            "state_vector": {},
            "residuals": {},
            "z_scores": {},
            "diagnostic_advisory": "Nominal",
            "is_valid": True,
        }

    return {
        "status": "active",
        **snapshot,
    }


@router.get("/history")
async def get_state_history(
    engine_id: Optional[str] = Query(None, description="Target engine ID"),
    limit: int = Query(50, ge=1, le=500, description="Max snapshots to retrieve"),
):
    """
    Retrieves chronological twin state snapshots and innovation residual trajectories.
    """
    snapshots = _history_repo.get_recent_snapshots(limit=limit, engine_id=engine_id)
    return {
        "count": len(snapshots),
        "engine_id": engine_id or "ALL",
        "snapshots": snapshots,
    }


@router.get("/sensors")
async def get_sensor_registry():
    """
    Returns the active canonical aero-piston sensor registry, valid ranges, and engineering units.
    """
    reg_path = "configs/sensor_registry.yaml"
    if not os.path.exists(reg_path):
        reg_path = "data/config/sensor_registry.yaml"

    if os.path.exists(reg_path):
        with open(reg_path, "r", encoding="utf-8") as f:
            registry = yaml.safe_load(f)
        return registry

    return {"error": "Sensor registry configuration not found"}


@router.get("/status")
async def get_telemetry_status():
    """
    Returns streaming processor queue statistics, backpressure state, and gateway status.
    """
    proc_status = _stream_processor.get_status()
    gw_status = _live_gateway.get_status()

    return {
        "processor": proc_status,
        "gateway": {
            "is_connected": gw_status.is_connected,
            "hardware_verified": gw_status.hardware_verified,
            "transport_protocol": gw_status.transport_protocol,
            "status_narrative": gw_status.status_narrative,
            "packets_received": gw_status.packets_received,
        },
        "twin_state_version": _twin_update_service.state_tracker.current_version,
    }


@router.get("/events")
async def get_telemetry_events(
    limit: int = Query(50, ge=1, le=500),
    severity: Optional[str] = Query(None),
):
    """
    Retrieves recent operational, quality, and diagnostic events.
    """
    events = _event_repo.get_recent_events(limit=limit, severity=severity)
    return {
        "count": len(events),
        "events": events,
    }
