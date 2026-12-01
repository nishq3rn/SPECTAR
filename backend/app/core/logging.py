"""
Project SPECTAR - Structured Logging Module
===========================================
Production-ready structured logging with console and file rotation.
Enforces aerospace traceability and correlation IDs.
"""

import os
import sys
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict
from backend.app.config.settings import settings


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as structured single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        log_payload: Dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
            "pid": os.getpid(),
        }

        # Include custom correlation attributes if attached to record
        if hasattr(record, "request_id"):
            log_payload["request_id"] = record.request_id
        if hasattr(record, "subsystem"):
            log_payload["subsystem"] = record.subsystem
        if hasattr(record, "extra_data") and isinstance(record.extra_data, dict):
            log_payload["details"] = record.extra_data

        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_payload)


def setup_logging() -> logging.Logger:
    """Initializes global root logger and application handlers."""
    log_level = getattr(logging, settings.SPECTAR_LOG_LEVEL.upper(), logging.INFO)
    os.makedirs(settings.SPECTAR_LOG_DIR, exist_ok=True)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Avoid duplicate handlers on re-initialization
    if root_logger.handlers:
        root_logger.handlers.clear()

    # 1. Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    if settings.SPECTAR_STRUCTURED_JSON_LOGGING:
        console_handler.setFormatter(StructuredJsonFormatter())
    else:
        console_format = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s (%(module)s:%(lineno)d): %(message)s"
        )
        console_handler.setFormatter(console_format)
    root_logger.addHandler(console_handler)

    # 2. File Handler (Persistent Application Log)
    log_file_path = os.path.join(settings.SPECTAR_LOG_DIR, "spectar_app.log")
    try:
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            log_file_path,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8"
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(StructuredJsonFormatter())
        root_logger.addHandler(file_handler)
    except Exception as e:
        sys.stderr.write(f"Failed to initialize rotating file log: {e}\n")

    logger = logging.getLogger("spectar")
    logger.info(
        "SPECTAR logging initialized",
        extra={"subsystem": "CORE", "extra_data": {"level": settings.SPECTAR_LOG_LEVEL, "env": settings.SPECTAR_ENV}}
    )
    return logger


logger = setup_logging()
