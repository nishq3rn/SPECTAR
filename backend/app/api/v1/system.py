"""
Project SPECTAR - System Information Route Handler
===================================================
Provides runtime configuration, target engine specifications, and feature status.
"""

import sys
from fastapi import APIRouter
from backend.app.config.settings import settings
from backend.app.schemas.health import SystemInfoResponse

router = APIRouter(tags=["System"])


@router.get("/system", response_model=SystemInfoResponse)
async def get_system_info() -> SystemInfoResponse:
    """Returns static and runtime metadata regarding SPECTAR engine and deployment."""
    return SystemInfoResponse(
        project_name=settings.PROJECT_NAME,
        version=settings.VERSION,
        environment=settings.SPECTAR_ENV,
        target_engine=settings.SPECTAR_TARGET_ENGINE,
        certification_basis=settings.SPECTAR_TARGET_ENGINE_CERT,
        api_prefix=settings.SPECTAR_API_PREFIX,
        tick_rate_hz=settings.SPECTAR_TELEMETRY_TICK_RATE_HZ,
        stale_timeout_sec=settings.SPECTAR_TELEMETRY_STALE_TIMEOUT_SEC,
        ring_buffer_capacity=settings.SPECTAR_RING_BUFFER_CAPACITY,
        python_version=sys.version.split()[0],
        database_path=settings.SPECTAR_SQLITE_PATH,
        active_features={
            "database_persistence": True,
            "physics_twin_austro_ae330": True,
            "real_time_streaming": True,
            "ai_residual_diagnostics": True,
            "mission_reliability": True,
            "voice_assistant_stub": True
        }
    )
