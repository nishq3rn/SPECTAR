"""
Project SPECTAR - API v1 Router Aggregation
============================================
Mounts all version 1 REST routes under /api/v1.
"""

from fastapi import APIRouter
from backend.app.api.v1.health import router as health_router
from backend.app.api.v1.system import router as system_router
from backend.app.api.v1.datasets import router as datasets_router
from backend.app.api.v1.telemetry import router as telemetry_router
from backend.app.api.v1.replay import router as replay_router
from backend.app.api.v1.diagnostics import router as diagnostics_router
from backend.app.api.v1.mission import router as mission_router
from backend.app.api.v1.voice import router as voice_router
from backend.app.api.v1.flights import router as flights_router
from backend.app.api.v1.settings import router as settings_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(system_router)
api_v1_router.include_router(datasets_router)
api_v1_router.include_router(telemetry_router)
api_v1_router.include_router(replay_router)
api_v1_router.include_router(diagnostics_router)
api_v1_router.include_router(mission_router)
api_v1_router.include_router(voice_router)
api_v1_router.include_router(flights_router)
api_v1_router.include_router(settings_router)

__all__ = ["api_v1_router"]
