"""
Project SPECTAR - Global Error Handling Middleware
===================================================
Catches and translates all exceptions into standardized ApiErrorResponse models.
Guarantees zero leakage of internal stack traces or secrets to clients.
"""

import uuid
import logging
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from backend.app.schemas.errors import ApiErrorResponse, ApiErrorDetail

logger = logging.getLogger("spectar.errors")


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handles standard HTTP exceptions (e.g. 404, 403, 401)."""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    error_detail = ApiErrorDetail(
        category="HTTP_ERROR",
        message=str(exc.detail),
        request_id=request_id,
        is_recoverable=exc.status_code < 500,
        details={"status_code": exc.status_code}
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiErrorResponse(error=error_detail).model_dump()
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handles Pydantic request body and query validation failures (422)."""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    # Sanitize validation error details
    clean_errors = []
    for err in exc.errors():
        clean_errors.append({
            "loc": [str(loc) for loc in err.get("loc", [])],
            "msg": err.get("msg", "Invalid parameter"),
            "type": err.get("type", "validation_error")
        })

    error_detail = ApiErrorDetail(
        category="VALIDATION_ERROR",
        message="Request payload failed schema validation",
        request_id=request_id,
        is_recoverable=True,
        details={"validation_errors": clean_errors}
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ApiErrorResponse(error=error_detail).model_dump()
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handles unhandled internal server exceptions (500). Never leaks stack trace."""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    logger.exception(
        f"Unhandled exception on {request.method} {request.url.path}: {exc}",
        extra={"request_id": request_id, "subsystem": "ERROR_HANDLER"}
    )
    error_detail = ApiErrorDetail(
        category="INTERNAL_SERVER_ERROR",
        message="An unexpected internal engine failure occurred. Event has been logged.",
        request_id=request_id,
        is_recoverable=False,
        details={"path": request.url.path}
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ApiErrorResponse(error=error_detail).model_dump()
    )
