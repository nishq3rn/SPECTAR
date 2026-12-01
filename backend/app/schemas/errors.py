"""
Project SPECTAR - Error Response Schemas
========================================
Standardized error contracts for REST API responses.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class ApiErrorDetail(BaseModel):
    """Standardized structured error payload."""
    category: str = Field(..., description="High-level error classification (e.g. VALIDATION_ERROR, NOT_FOUND, DATABASE_UNAVAILABLE)")
    message: str = Field(..., description="Human-readable explanation of error condition")
    request_id: Optional[str] = Field(default=None, description="Correlation identifier for tracing")
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_recoverable: bool = Field(default=True, description="Indicates whether client retry may succeed")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Safe contextual metadata (no stack traces)")


class ApiErrorResponse(BaseModel):
    """Envelope model for error responses."""
    error: ApiErrorDetail
