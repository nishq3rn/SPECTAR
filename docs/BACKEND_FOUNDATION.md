# Project SPECTAR — Backend Architecture & Foundation
**Document ID:** `SPEC-DOC-014`  
**Phase:** `Phase 1: Repository Foundation & Core Architecture`  
**Classification:** Backend Engineering Specification  
**Revision:** `1.0.0`

---

## 1. Architectural Overview

The backend of Project **SPECTAR** is an asynchronous, high-concurrency aerospace telemetry and digital twin gateway built on **FastAPI** and **Python 3.14**. It acts as the ground station orchestration bridge between raw flight telemetry, physical engine models, ML diagnostic pipelines, and the operator user interface.

```
+-------------------------------------------------------------------------+
|                         FastAPI ASGI Gateway                            |
|                                                                         |
|  +------------------------+  +---------------------------------------+  |
|  |  CorrelationMiddleware  |  |  Structured JSON Logging (Rotating)   |  |
|  |  (X-Request-ID Tracer)  |  |  (spectar.api, spectar.db, etc.)     |  |
|  +-----------+------------+  +-------------------+-------------------+  |
|              |                                   |                      |
|  +-----------v-----------------------------------v-------------------+  |
|  |             Standardized Exception Handlers (404/422/500)         |  |
|  +-----------------------------------+-------------------------------+  |
|                                      |                                  |
|  +-----------------------------------v-------------------------------+  |
|  |                      API v1 Route Aggregator                      |  |
|  |   +-------------------+  +-----------------+  +---------------+   |  |
|  |   | /api/v1/health    |  | /api/v1/system  |  | /api/v1/data  |   |  |
|  |   +---------+---------+  +--------+--------+  +-------+-------+   |  |
|  +-------------|---------------------|-------------------|-----------+  |
+----------------|---------------------|-------------------|--------------+
                 |                     |                   |
                 v                     v                   v
      +---------------------+ +-----------------+ +-------------------+
      | AsyncDatabaseManager| | Pydantic Models | | SQLite Engine     |
      | (aiosqlite WAL)     | | (Health/Engine) | | (spectar.db)      |
      +---------------------+ +-----------------+ +-------------------+
```

---

## 2. Core Architectural Components

### 2.1 Centralized Typed Settings (`backend.app.config.settings`)
All runtime configuration is managed through Pydantic Settings (`pydantic-settings` v2), providing strict type validation, default fallback values, and environment variable overrides without ad-hoc `os.getenv` calls.

```python
class AppSettings(BaseSettings):
    spectar_env: Literal["development", "staging", "production"] = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    host: str = "127.0.0.1"
    port: int = 8000
    target_engine: str = "AUSTRO_E4P_AE330"
    tcds_number: str = "EASA.E.200 Issue 12"
    telemetry_tick_rate_hz: float = 10.0
    telemetry_stale_timeout_sec: float = 2.0
    ring_buffer_capacity: int = 3600
    database_url: str = "sqlite+aiosqlite:///./data/spectar.db"
    sqlite_db_path: Path = Path("./data/spectar.db")
    log_level: str = "INFO"
    log_file_path: Path = Path("./logs/spectar_app.log")
```

### 2.2 Modern ASGI Lifecycle (`@asynccontextmanager lifespan`)
Deprecated Starlette `@app.on_event("startup")` and `@app.on_event("shutdown")` decorators have been replaced with the modern ASGI Lifespan protocol. The lifespan manager:
1. Automatically initializes the SQLite WAL database connection pool upon gateway launch.
2. Creates necessary tables (`system_metadata`, `engine_configs`, `datasets`, etc.) idempotently.
3. Inserts baseline Austro AE330 certified parameters if absent.
4. Cleanly flushes buffers and closes database handles upon SIGTERM/SIGINT.

### 2.3 Correlation Tracing & Timing Middleware (`backend.app.middleware.correlation`)
Every incoming HTTP request is assigned a unique UUIDv4 correlation identifier (or adopts the client's `X-Request-ID` header if provided). The middleware records high-resolution wall-clock execution time and injects:
- `X-Request-ID`: Distributed tracing identifier across frontend, backend, and logs.
- `X-Response-Time-Ms`: High-precision request execution latency in milliseconds.

### 2.4 Structured JSON Logging (`backend.app.core.logging`)
A custom `JSONFormatter` writes structured JSON events to standard output and a rotating file handler at `./logs/spectar_app.log` (50 MB limit, 5 backup generations). Every log entry contains:
- `timestamp`: ISO-8601 UTC timestamp.
- `level`: Log level (`INFO`, `WARNING`, `ERROR`).
- `logger`: Subsystem logger name (`spectar.api`, `spectar.db`, etc.).
- `message`: Human-readable operational summary.
- `request_id`: Active correlation ID (or `SYSTEM`).
- `subsystem`: Target aerospace domain component.
- `pid`, `module`, `line`: Precise execution origin.

### 2.5 Canonical Error Handling Envelopes (`backend.app.middleware.errors`)
Custom exception handlers intercept Starlette HTTP exceptions, Pydantic validation errors (422 Unprocessable Entity), and unexpected Python 500 runtime exceptions. All errors are rendered in the canonical `ApiErrorResponse` envelope:

```json
{
  "error": {
    "category": "HTTP_ERROR",
    "message": "Endpoint /api/v1/invalid not found",
    "request_id": "f27032a1-6157-4c95-91a7-949182a26da2",
    "timestamp": "2026-11-16T15:19:46.345334Z",
    "is_recoverable": true,
    "details": null
  }
}
```

---

## 3. Endpoints Implemented in Phase 1

| Path | Method | Schema Contract | Description |
| :--- | :--- | :--- | :--- |
| `/health` | `GET` | `SystemHealthResponse` | Root health check for reverse proxies, load balancers, and monitoring. |
| `/api/v1/health` | `GET` | `SystemHealthResponse` | Deep versioned health probe reporting database latency, twin status, and subsystem health. |
| `/api/v1/system` | `GET` | `SystemInfoResponse` | Detailed runtime manifest reporting Austro AE330 specifications, FADEC parameters, and active feature gates. |
| `/api/v1/datasets`| `GET` | `DatasetListResponse` | Catalog query returning registered flight logs, formats, row counts, and verification status. |

---

## 4. Verification & Testing

The backend architecture is verified by 13 automated tests across `backend/tests/` and `tests/`:
1. `test_database_manager_in_memory_or_temp_initialization`: Verifies isolated schema creation and WAL pragma application.
2. `test_database_manager_reports_failure_on_invalid_path`: Validates database error reporting when file paths are inaccessible.
3. `test_correlation_id_is_propagated_in_headers`: Confirms `X-Request-ID` and timing header injection.
4. `test_not_found_returns_structured_api_error_schema`: Confirms standard error envelope on 404.
5. `test_root_health_returns_200_and_valid_schema`: Validates complete root health payload.
6. `test_api_v1_health_matches_root_health`: Confirms parity between root and `/api/v1/health`.
7. `test_system_info_returns_austro_ae330_spec`: Confirms certified takeoff power (132 kW) and EASA TCDS E.200 basis.
8. `test_datasets_endpoint_returns_catalog`: Confirms SQLite dataset table querying.
9. `test_contract_health_schema`: Validates frontend-backend contract compliance.
10. `test_contract_system_info_schema`: Validates full system manifest serialization.
11. `test_contract_datasets_schema`: Validates dataset list schema.
12. `test_contract_error_response_schema`: Validates structured error envelope contract.
13. `test_contract_client_request_id_reflection`: Validates custom client request ID round-trip reflection.
