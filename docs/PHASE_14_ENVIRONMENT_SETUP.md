# PROJECT SPECTAR — PHASE 14 SPECIFICATION DOCUMENT
## Document Identifier: `SPEC-DOC-218`
## Title: Environment Configuration, Dependency Management & Startup Verification
## Classification: SENSITIVE AEROSPACE EMBEDDED SYSTEM PROTOTYPE — SIH26054
## Version: 1.0.0
## Date: 2026-11-18
## Author: Senior DevOps Architect & Systems Integration Lead, PROJECT SPECTAR

---

### Executive Summary

This specification governs the environment provisioning, dependency constraints, configuration variable schemas, and pre-flight validation mechanisms for PROJECT SPECTAR. The procedure guarantees deterministic, zero-configuration-drift reproducibility across native macOS/Linux developer workstations, containerized environments, and isolated ground control station (GCS) laptops.

---

### 1. Platform & Toolchain Requirements

| Component | Target Version | Supported Range | Verification Command |
| :--- | :--- | :--- | :--- |
| **Operating System** | macOS 14+ / Linux Ubuntu 22.04+ | Darwin / POSIX | `uname -srm` |
| **Python Runtime** | 3.11.x / 3.12.x / 3.14.x | $\ge 3.10$ | `python3 --version` |
| **Node.js Runtime** | 20.x LTS / 24.x | $\ge 20.0.0$ | `node --version` |
| **npm Package Manager**| 10.x / 11.x | $\ge 10.0.0$ | `npm --version` |
| **Docker Engine (Opt)**| 24.x+ | $\ge 20.10.0$ | `docker --version` |
| **Docker Compose (Opt)**| 2.20+ | Compose v2 | `docker-compose version` |

---

### 2. Dependency Management & Pinning

#### 2.1 Backend Dependencies (`backend/requirements.txt`)
All Python dependencies are declared with explicit lower-bound version constraints in `backend/requirements.txt`:
```
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
pydantic>=2.10.0
pydantic-settings>=2.6.0
aiosqlite>=0.20.0
numpy>=2.0.0
scipy>=1.14.0
pandas>=2.2.0
scikit-learn>=1.5.0
joblib>=1.4.0
websockets>=13.0
httpx>=0.27.0
pytest>=8.3.0
pytest-asyncio>=0.24.0
```

#### 2.2 Frontend Dependencies (`frontend/package.json`)
The GCS frontend dependencies are managed via npm. Production builds compile to static JavaScript ES modules (`frontend/dist/`), removing any runtime dependency on Node.js in deployed mode.

---

### 3. Environment Variable Binding Schema

Environment variables are bound at runtime into Pydantic v2 type-safe settings (`backend/app/config/settings.py`). A canonical template is maintained at `.env.example`.

To initialize the environment:
```bash
cp .env.example .env
```

| Key | Type | Default | Operational Impact |
| :--- | :--- | :--- | :--- |
| `SPECTAR_ENV` | `str` | `development` | Switches logging format and exception disclosures |
| `SPECTAR_DEBUG` | `bool` | `true` | Toggles OpenAPI interactive docs (`/docs`) |
| `SPECTAR_API_HOST` | `str` | `127.0.0.1` | Network interface (`0.0.0.0` inside containers) |
| `SPECTAR_API_PORT` | `int` | `8000` | Gateway listening port |
| `SPECTAR_API_PREFIX` | `str` | `/api/v1` | Root API namespace prefix |
| `SPECTAR_CORS_ORIGINS` | `list` | `http://localhost:5173,...` | Whitelisted browser origins |
| `SPECTAR_TARGET_ENGINE`| `str` | `AUSTRO_E4P_AE330` | Validated engine dynamics calibration target |
| `SPECTAR_SQLITE_PATH` | `str` | `./data/spectar.db` | Operational database file location |
| `SPECTAR_LOG_DIR` | `str` | `./logs` | Structured audit log destination |
| `SPECTAR_LOG_LEVEL` | `str` | `INFO` | Minimal logger severity threshold |
| `SPECTAR_TELEMETRY_TICK_RATE_HZ` | `float`| `10.0` | Digital twin solver update frequency |
| `SPECTAR_TELEMETRY_STALE_TIMEOUT_SEC` | `float`| `2.0` | Sensor dropout watchdog trigger |
| `SPECTAR_RING_BUFFER_CAPACITY` | `int` | `3600` | Sliding window telemetry frame depth |

---

### 4. Automated Pre-Flight Integrity Verification

Before launching the SPECTAR platform, the automated pre-flight integrity utility must be executed:

```bash
python3 scripts/validate_environment.py
```

The script verifies 5 mandatory operational criteria:
1. **Python Dependencies:** Validates runtime imports and minimum version compatibility.
2. **System Configurations:** Ensures all 9 authoritative YAML specification files exist in `configs/` and are non-empty.
3. **Validated AI Models:** Inspects all 10 serialized `.joblib` model artifacts in `artifacts/models/validated/`, confirming successful deserialization and model type integrity.
4. **Persistent Database:** Connects to `data/spectar.db`, verifies schema existence, and confirms table accessibility (`system_metadata`, `telemetry_sessions`, `health_assessments`, etc.).
5. **Frontend Production Bundle:** Verifies that `frontend/dist/index.html` and compiled assets are present.

**Exit Codes:**
- `0`: All integrity gates passed (100% ready for startup).
- `1`: Validation error detected (system prevents unsafe execution).
