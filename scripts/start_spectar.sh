#!/usr/bin/env bash
# ==============================================================================
# PROJECT SPECTAR - System Launch Script
# Usage:
#   ./scripts/start_spectar.sh           # Launch production unified server
#   ./scripts/start_spectar.sh --dev     # Launch dual-server development mode
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${ROOT_DIR}"

# 1. Environment template check
if [ ! -f ".env" ]; then
    echo "[!] No .env file found. Copying from .env.example..."
    cp .env.example .env
fi

# 2. Run pre-flight integrity validator
echo "[*] Running pre-flight system integrity validation..."
python3 scripts/validate_environment.py

# 3. Handle Launch Modes
if [ "$1" == "--dev" ]; then
    echo "[*] Starting SPECTAR in DEVELOPMENT mode (Backend: 8000, Frontend: 5173)..."
    
    # Trap Ctrl+C and exit gracefully
    trap 'echo ""; echo "[*] Stopping services..."; kill 0' SIGINT SIGTERM EXIT

    python3 -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload &
    BACKEND_PID=$!

    cd frontend && npm run dev &
    FRONTEND_PID=$!

    wait
else
    echo "[*] Starting SPECTAR in PRODUCTION mode (Unified Gateway: Port 8000)..."
    python3 scripts/start_spectar.py
fi
