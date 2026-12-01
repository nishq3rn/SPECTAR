"""
PROJECT SPECTAR - Recorded Replay API Endpoints (v1)
Controls playback of historical telemetry datasets and physics simulation replays.
"""

from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Query, Body
from pydantic import BaseModel, Field
import os
import pandas as pd

from telemetry.sources.recorded_replay import RecordedReplayAdapter
from telemetry.twin_integration.twin_update_service import TwinUpdateService
from telemetry.streaming.stream_processor import StreamProcessor
from telemetry.ingestion.ingestion_service import IngestionService

router = APIRouter(prefix="/replay", tags=["replay"])

# Global replay adapter instance
_replay_adapter = RecordedReplayAdapter()
_ingestion_service = IngestionService()
_twin_update_service = TwinUpdateService()


class ReplayStartRequest(BaseModel):
    dataset_path: Optional[str] = Field(None, description="Path to CSV or Parquet dataset")
    scenario_name: Optional[str] = Field("takeoff_climb", description="Scenario if running simulation")
    speed_multiplier: float = Field(1.0, ge=0.1, le=100.0)
    engine_id: str = "AE330_HIST_001"


class ReplaySeekRequest(BaseModel):
    index: int = Field(..., ge=0)


class ReplaySpeedRequest(BaseModel):
    speed_multiplier: float = Field(..., ge=0.1, le=100.0)


@router.post("/start")
async def start_replay(req: ReplayStartRequest):
    """
    Initializes and starts a replay session from a dataset file or synthetic scenario.
    """
    global _replay_adapter

    path = req.dataset_path
    # If no path specified, attempt to locate an existing processed or synthetic dataset
    if not path or not os.path.exists(path):
        candidates = [
            "data/synthetic/austro_ae330_synthetic_telemetry.csv",
            "data/interim/processed_real_telemetry.csv",
            "data/processed/model_ready_telemetry.csv",
        ]
        for c in candidates:
            if os.path.exists(c):
                path = c
                break

    if not path or not os.path.exists(path):
        # Create a fallback 100-step baseline dataframe for demonstration
        import numpy as np
        ts = np.linspace(0, 10, 100)
        df_fallback = pd.DataFrame({
            "timestamp_s": ts,
            "engine_speed_rpm": 2100.0 + 50.0 * np.sin(ts),
            "manifold_pressure_bar": 1.25 + 0.05 * np.sin(ts),
            "oil_temperature_c": 85.0 + 0.1 * ts,
            "coolant_temperature_c": 82.0 + 0.05 * ts,
            "oil_pressure_bar": 4.5 - 0.02 * ts,
            "fuel_flow_lph": 24.0 + 0.5 * np.sin(ts),
            "cylinder_head_temperature_c": 140.0 + 0.2 * ts,
            "exhaust_gas_temperature_c": 680.0 + 1.0 * ts,
        })
        _replay_adapter = RecordedReplayAdapter(
            source_data=df_fallback,
            engine_id=req.engine_id,
            speed_multiplier=req.speed_multiplier,
        )
    else:
        _replay_adapter = RecordedReplayAdapter(
            source_path=path,
            engine_id=req.engine_id,
            speed_multiplier=req.speed_multiplier,
        )

    success = _replay_adapter.play()
    return {
        "status": "playing" if success else "failed",
        "progress": _replay_adapter.get_progress_info(),
    }


@router.post("/step")
async def step_replay():
    """
    Steps the replay adapter forward by 1 record, processes it through ingestion,
    and updates the digital-twin state.
    """
    msg = _replay_adapter.step()
    if not msg:
        return {
            "status": "completed",
            "message": "End of dataset reached or no dataset loaded.",
            "progress": _replay_adapter.get_progress_info(),
        }

    # Run ingestion and update twin
    ingest_res = _ingestion_service.process_raw_dict({
        "message_id": msg.message_id,
        "source_id": msg.source_id,
        "source_mode": msg.source_mode,
        "timestamp": msg.timestamp,
        "engine_id": msg.engine_id,
        "sequence_number": msg.sequence_number,
        "payload": msg.payload,
        "provenance_metadata": msg.provenance_metadata,
    })

    twin_res = None
    if ingest_res.success and ingest_res.message:
        twin_res = _twin_update_service.update_from_message(ingest_res.message)

    return {
        "status": "stepped",
        "message_id": msg.message_id,
        "timestamp": msg.timestamp,
        "twin_updated": twin_res.success if twin_res else False,
        "health_index": twin_res.health_index if twin_res else 1.0,
        "progress": _replay_adapter.get_progress_info(),
    }


@router.post("/pause")
async def pause_replay():
    """Pauses the replay playback."""
    _replay_adapter.pause()
    return {"status": "paused", "progress": _replay_adapter.get_progress_info()}


@router.post("/resume")
async def resume_replay():
    """Resumes playback."""
    _replay_adapter.resume()
    return {"status": "resumed", "progress": _replay_adapter.get_progress_info()}


@router.post("/stop")
async def stop_replay():
    """Stops playback and resets pointer."""
    _replay_adapter.stop()
    return {"status": "stopped", "progress": _replay_adapter.get_progress_info()}


@router.post("/seek")
async def seek_replay(req: ReplaySeekRequest):
    """Seeks to a specific record row index."""
    success = _replay_adapter.seek(req.index)
    if not success:
        raise HTTPException(status_code=400, detail=f"Invalid seek index {req.index}")
    return {"status": "seek_complete", "progress": _replay_adapter.get_progress_info()}


@router.post("/speed")
async def set_replay_speed(req: ReplaySpeedRequest):
    """Sets speed multiplier (0.1x to 100.0x)."""
    _replay_adapter.set_speed(req.speed_multiplier)
    return {"status": "speed_updated", "progress": _replay_adapter.get_progress_info()}


@router.get("/status")
async def get_replay_status():
    """Returns current replay progress and state."""
    return _replay_adapter.get_progress_info()
