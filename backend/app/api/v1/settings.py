"""
PROJECT SPECTAR — System Technical Configuration & TCDS API Endpoints (v1)
Exposes engine specs, certified limits vs experimental bounds, threshold overrides,
and configuration change audit history with live propagation to telemetry analysis.
"""

from typing import Any, Dict
from fastapi import APIRouter
from pydantic import BaseModel

from configs.runtime_config_manager import default_config_manager
from telemetry.streaming.flight_orchestrator import default_flight_orchestrator

router = APIRouter(prefix="/settings", tags=["System Settings"])


class SettingsUpdateRequest(BaseModel):
    updates: Dict[str, Any]
    summary: str = "Operator threshold / runtime settings update"


@router.get("/configuration")
async def get_system_configuration():
    """Returns active technical configuration, manufacturer TCDS references, and audit log."""
    return {
        "configuration": default_config_manager.get_config(),
        "history": default_config_manager.get_history(limit=30),
    }


@router.put("/configuration")
async def update_system_configuration(req: SettingsUpdateRequest):
    """Updates configuration, logs audit entry, and propagates immediately to active flight evaluations."""
    updated = default_config_manager.update_config(req.updates, summary=req.summary)
    # Propagate immediately to current flight observation without advancing clock
    if default_flight_orchestrator.active_dataset and default_flight_orchestrator.current_index > 0:
        idx = default_flight_orchestrator.current_index - 1
        t_sec = default_flight_orchestrator.active_dataset.timestamps_sec[idx]
        canon = default_flight_orchestrator.active_dataset.records[idx]
        raw = default_flight_orchestrator.active_dataset.raw_records[idx]
        lbl = default_flight_orchestrator.active_dataset.labels_per_step[idx]
        prof = default_flight_orchestrator.active_dataset.engine_profile
        default_flight_orchestrator._process_observation(idx, t_sec, canon, raw, lbl, prof, force_ml=False)
        await default_flight_orchestrator._broadcast_state()
    return {
        "status": "UPDATED",
        "configuration": updated,
        "history": default_config_manager.get_history(limit=30),
    }
