"""
Project SPECTAR - FastAPI Application Gateway
==============================================
Main application entrypoint configuring lifespan events, middleware,
error handlers, and versioned routing.
"""

import os
import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.app.config.settings import settings
from backend.app.core.logging import logger
from backend.app.database.connection import db_manager
from backend.app.middleware.correlation import CorrelationIdMiddleware
from backend.app.middleware.errors import (
    http_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from backend.app.api.v1 import api_v1_router
from backend.app.api.v1.health import router as root_health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manages application startup initialization and graceful shutdown."""
    logger.info(
        f"Starting {settings.PROJECT_NAME} v{settings.VERSION} [{settings.SPECTAR_ENV}]",
        extra={"subsystem": "GATEWAY", "extra_data": {"target_engine": settings.SPECTAR_TARGET_ENGINE}}
    )
    # 1. Initialize Database Schema
    try:
        await db_manager.initialize()
        logger.info("Operational database initialized successfully", extra={"subsystem": "DATABASE"})
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}", extra={"subsystem": "DATABASE"})

    yield

    try:
        from telemetry.streaming.flight_orchestrator import default_flight_orchestrator
        await default_flight_orchestrator.shutdown()
    except Exception:
        pass
    logger.info("Shutting down SPECTAR Gateway cleanly", extra={"subsystem": "GATEWAY"})


def create_application() -> FastAPI:
    """Application factory for FastAPI instance."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION,
        docs_url="/docs" if settings.SPECTAR_DEBUG else None,
        redoc_url="/redoc" if settings.SPECTAR_DEBUG else None,
        openapi_url="/openapi.json" if settings.SPECTAR_DEBUG else None,
        lifespan=lifespan
    )

    # 1. CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.SPECTAR_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Response-Time-Ms"]
    )

    # 2. Correlation ID Middleware
    app.add_middleware(CorrelationIdMiddleware)

    # 3. Exception Handlers
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # 4. Route Mounting
    # Root level health for container health-checks
    app.include_router(root_health_router)
    # Versioned API routes under /api/v1
    app.include_router(api_v1_router, prefix=settings.SPECTAR_API_PREFIX)

    # 5. Static Frontend Asset Mounting (Single-Port Production Deployment)
    dist_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
    if os.path.exists(dist_dir) and os.path.exists(os.path.join(dist_dir, "index.html")):
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=dist_dir, html=True), name="static_frontend")

    return app


app = create_application()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app.main:app",
        host=settings.SPECTAR_API_HOST,
        port=settings.SPECTAR_API_PORT,
        reload=settings.SPECTAR_DEBUG
    )
