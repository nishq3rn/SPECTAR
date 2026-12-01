"""
Project SPECTAR - Configuration Management
===========================================
Type-safe configuration loaded from environment variables using Pydantic Settings.
Supports development, testing, and production profiles.
"""

import os
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    """Core application settings with environment variable bindings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # Project Identity
    PROJECT_NAME: str = "Project SPECTAR API"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = (
        "AI-Enabled Real-Time Digital Twin System for Health Monitoring, "
        "Fault Prediction and Mission Reliability of Aero-Piston Engines in MALE UAVs."
    )

    # Environment
    SPECTAR_ENV: str = Field(default="development", description="Environment profile (development, testing, production)")
    SPECTAR_DEBUG: bool = Field(default=True, description="Enable debug logging and OpenAPI auto-docs")

    # Network Bindings
    SPECTAR_API_HOST: str = Field(default="127.0.0.1", description="Host interface for server binding")
    SPECTAR_API_PORT: int = Field(default=8000, description="Port for HTTP and WebSocket server")
    SPECTAR_API_PREFIX: str = Field(default="/api/v1", description="Versioned API prefix")

    # CORS Allowed Origins
    SPECTAR_CORS_ORIGINS: Union[str, List[str]] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
        description="Allowed origins for CORS policy"
    )

    # Target Engine Configuration
    SPECTAR_TARGET_ENGINE: str = Field(default="AUSTRO_E4P_AE330", description="Primary target propulsion model")
    SPECTAR_TARGET_ENGINE_CERT: str = Field(default="EASA.E.200 Issue 12", description="Certifying authority basis")

    # Storage & Persistence
    SPECTAR_SQLITE_PATH: str = Field(default="./data/spectar.db", description="Path to embedded SQLite operational database")
    SPECTAR_DUCKDB_PATH: str = Field(default="./data/spectar_olap.duckdb", description="Path to embedded DuckDB OLAP database")
    SPECTAR_DATA_ROOT: str = Field(default="./data", description="Root directory for managed data")
    SPECTAR_LOG_DIR: str = Field(default="./logs", description="Directory for structured log files")

    # Streaming & Telemetry Constraints
    SPECTAR_TELEMETRY_TICK_RATE_HZ: float = Field(default=10.0, description="Telemetry stream update frequency")
    SPECTAR_TELEMETRY_STALE_TIMEOUT_SEC: float = Field(default=2.0, description="Seconds before telemetry flagged stale")
    SPECTAR_RING_BUFFER_CAPACITY: int = Field(default=3600, description="Frames stored in sliding ring buffer (1 hr @ 1Hz)")
    SPECTAR_SYNC_QUALITY_THRESHOLD: float = Field(default=95.0, description="Minimum sync quality percentage for nominal twin")

    # Observability
    SPECTAR_LOG_LEVEL: str = Field(default="INFO", description="Minimum log level threshold")
    SPECTAR_STRUCTURED_JSON_LOGGING: bool = Field(default=True, description="Format logs as structured JSON")

    @field_validator("SPECTAR_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


# Global singleton instance
settings = AppSettings()
