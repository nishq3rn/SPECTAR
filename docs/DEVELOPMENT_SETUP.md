# Project SPECTAR — Development Setup & Operational Runbook
**Document ID:** `SPEC-DOC-013`  
**Phase:** `Phase 1: Repository Foundation & Core Architecture`  
**Classification:** Operational Guide & Developer Manual  
**Revision:** `1.0.0`

---

## 1. System Requirements & Prerequisites

Project **SPECTAR** requires modern Python and Node.js environments capable of executing asynchronous I/O, heavy computational modeling, and low-latency client rendering.

| Component | Minimum Version | Verified Environment | Purpose |
| :--- | :--- | :--- | :--- |
| **Operating System** | macOS 14+, Linux x86_64 / aarch64, Windows WSL2 | macOS Darwin (ARM64) | Ground station execution host |
| **Python** | Python 3.11+ | Python 3.14.7 | FastAPI backend, ML, physics engine, data pipelines |
| **Node.js** | Node.js 18.x LTS+ | Node.js v24.21.0 | React 19 / Vite single-page frontend application |
| **NPM** | NPM 9.x+ | NPM 11.19.0 | Frontend package management and testing |
| **SQLite** | SQLite 3.35.0+ (WAL support) | Built-in SQLite 3.45+ | Persistent operational metadata & registry storage |

---

## 2. Environment Configuration

SPECTAR uses centralized, typed configuration driven by `.env` and Pydantic Settings.

### Step 1: Initialize Local Environment File
Copy the environment template provided in the repository root:
```bash
cp .env.example .env
```

### Step 2: Configure Environment Variables
Edit `.env` to match your local setup:
```env
# SPECTAR Core Configuration
SPECTAR_ENV=development
DEBUG=True
API_V1_PREFIX=/api/v1
HOST=127.0.0.1
PORT=8000

# SQLite Persistence Layer
DATABASE_URL=sqlite+aiosqlite:///./data/spectar.db
SQLITE_DB_PATH=./data/spectar.db

# Target Engine Configuration
TARGET_ENGINE=AUSTRO_E4P_AE330
TCDS_NUMBER=EASA.E.200 Issue 12

# Real-Time Telemetry & Processing
TELEMETRY_TICK_RATE_HZ=10.0
TELEMETRY_STALE_TIMEOUT_SEC=2.0
RING_BUFFER_CAPACITY=3600

# Logging & Observability
LOG_LEVEL=INFO
LOG_FILE_PATH=./logs/spectar_app.log
LOG_ROTATION=50 MB
LOG_RETENTION=10 days
```

---

## 3. Python Backend Installation & Setup

### Step 1: Create or Activate Virtual Environment (Recommended)
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 2: Install Python Dependencies
```bash
pip install -r backend/requirements.txt
```
*Note: Key libraries include `fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `aiosqlite`, `scikit-learn`, `scipy`, `pandas`, `numpy`, and `pytest`.*

### Step 3: Initialize SQLite Operational Database
The database is initialized automatically during backend startup, but can also be manually initialized via standalone script:
```bash
python3 -m scripts.init_db
```
*This creates `./data/spectar.db` in SQLite Write-Ahead Logging (WAL) mode and populates system metadata, baseline engine configs, and dataset catalog entries.*

---

## 4. Frontend Application Installation & Setup

### Step 1: Install Node Dependencies
```bash
cd frontend
npm install
cd ..
```

### Step 2: Verify Frontend Build Pipeline
```bash
cd frontend
npm run build
cd ..
```

---

## 5. Starting the Application Services

SPECTAR is designed to run in a dual-service setup (FastAPI Backend + Vite Frontend Development Server).

### Terminal 1: Launch Backend Gateway
```bash
# From repository root
python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
*Verification:* Navigate to `http://127.0.0.1:8000/health` or `http://127.0.0.1:8000/docs` (Swagger UI).

### Terminal 2: Launch Frontend Single-Page App
```bash
# From repository root
cd frontend
npm run dev
```
*Verification:* Open `http://localhost:5173/` in your browser. The UI will automatically connect to the backend gateway at `http://127.0.0.1:8000` via Vite reverse-proxy.

---

## 6. Running the Automated Test Suites

Project SPECTAR enforces 100% pass rates across backend, contract, and frontend verification suites.

### 1. Run Complete Python Backend & Integration Test Suite
```bash
# Execute from project root
pytest -v
```
*Executes all 13 unit, database resilience, schema contract, and error envelope tests in `backend/tests/` and `tests/`.*

### 2. Run Automated Frontend Contract Verification
```bash
# Execute from project root
node frontend/tests/test_frontend_contracts.mjs
```
*Verifies that TypeScript interface models, API endpoints, error handling envelopes, and offline detection adhere strictly to the backend Pydantic schemas.*

---

## 7. Common Troubleshooting Scenarios

### Issue A: `ModuleNotFoundError: No module named 'backend'`
- **Cause:** Python path does not include the project root directory.
- **Resolution:** Run pytest using `pytest -v` (which references `pytest.ini` with `pythonpath = .`) or explicitly execute with `python3 -m pytest backend/tests/ -v`.

### Issue B: Database Locked or Unavailable (`sqlite3.OperationalError: database is locked`)
- **Cause:** Unclosed concurrent connections or missing WAL mode.
- **Resolution:** Verify that `PRAGMA journal_mode = WAL;` is active. Remove stale lock files in `./data/` if an ungraceful crash occurred during testing:
  ```bash
  rm -f data/spectar.db-shm data/spectar.db-wal
  ```

### Issue C: Frontend Shows "Ground Station Gateway Disconnected"
- **Cause:** Backend server is not running on port 8000 or CORS origin is rejected.
- **Resolution:** Verify backend process is alive on `127.0.0.1:8000`:
  ```bash
  curl -i http://127.0.0.1:8000/api/v1/health
  ```
  Ensure `frontend/vite.config.ts` has the proxy configured to `http://127.0.0.1:8000`.
