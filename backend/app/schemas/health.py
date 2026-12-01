"""
Project SPECTAR - Health & System Schemas
=========================================
Pydantic contracts for system health, dependencies, and environment status.
"""

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class DatabaseHealthStatus(BaseModel):
    """Health metrics for operational database."""
    status: str = Field(..., description="Connection status (connected, disconnected)")
    engine: str = Field(default="sqlite_wal")
    latency_ms: float = Field(..., description="Query response round-trip latency in ms")
    tables_count: Optional[int] = Field(default=None)
    is_healthy: bool = Field(...)
    error: Optional[str] = Field(default=None)


class TwinEngineStatus(BaseModel):
    """Digital twin core initialization state."""
    target_model: str = Field(default="AUSTRO_E4P_AE330")
    certified_tcds: str = Field(default="EASA.E.200 Issue 12")
    state: str = Field(default="INITIALIZED")
    sync_quality_pct: float = Field(default=100.0)


class SystemHealthResponse(BaseModel):
    """Comprehensive health check response model."""
    status: str = Field(..., description="Overall health classification (healthy, degraded, unhealthy)")
    service: str = Field(default="SPECTAR API Gateway")
    version: str = Field(...)
    environment: str = Field(...)
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    database: DatabaseHealthStatus
    twin_engine: TwinEngineStatus
    subsystems: Dict[str, str] = Field(
        default={
            "physics_twin": "READY",
            "telemetry_streamer": "READY",
            "diagnostic_ai": "STANDBY",
            "mission_reliability": "READY"
        }
    )


class SystemInfoResponse(BaseModel):
    """Detailed runtime environment and specification manifest."""
    project_name: str
    version: str
    environment: str
    target_engine: str
    certification_basis: str
    api_prefix: str
    tick_rate_hz: float
    stale_timeout_sec: float
    ring_buffer_capacity: int
    python_version: str
    database_path: str
    active_features: Dict[str, bool]
