#!/usr/bin/env python3
"""
PROJECT SPECTAR - Unified Cross-Platform System Launcher
========================================================
Executes pre-flight integrity verification, checks database and AI models,
and launches the SPECTAR Unified Gateway with graceful shutdown handling.
"""

import sys
import os
import signal
import subprocess
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

# Terminal colors
GREEN = "\033[92m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def run_preflight_validation() -> bool:
    print(f"{BOLD}{CYAN}[1/3] Running Pre-Flight System Integrity Check...{RESET}")
    res = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "validate_environment.py")])
    return res.returncode == 0


def main():
    print(f"\n{BOLD}{GREEN}======================================================================{RESET}")
    print(f"{BOLD}{GREEN}       PROJECT SPECTAR: MALE UAV PROPULSION DIGITAL TWIN SYSTEM       {RESET}")
    print(f"{BOLD}{GREEN}     Austro Engine E4P / AE330 • SIH26054 Final Delivery Prototype     {RESET}")
    print(f"{BOLD}{GREEN}======================================================================{RESET}\n")

    # Step 1: Pre-flight validation
    if not run_preflight_validation():
        print(f"\n{BOLD}{YELLOW}[ERROR] Pre-flight validation failed. Aborting startup.{RESET}")
        sys.exit(1)

    # Step 2: Read settings
    from backend.app.config.settings import settings
    host = settings.SPECTAR_API_HOST
    port = settings.SPECTAR_API_PORT
    env = settings.SPECTAR_ENV
    debug = settings.SPECTAR_DEBUG

    print(f"\n{BOLD}{CYAN}[2/3] Configuration Loaded Successfully:{RESET}")
    print(f"      Host / Port : http://{host}:{port}")
    print(f"      Environment : {env.upper()} (Debug: {debug})")
    print(f"      Propulsion  : {settings.SPECTAR_TARGET_ENGINE} ({settings.SPECTAR_TARGET_ENGINE_CERT})")
    print(f"      Database    : {settings.SPECTAR_SQLITE_PATH}")

    # Step 3: Check production frontend assets
    dist_index = ROOT_DIR / "frontend" / "dist" / "index.html"
    if dist_index.exists():
        print(f"      Frontend UI : Mounted at root (http://{host}:{port}/)")
    else:
        print(f"      Frontend UI : Dev proxy mode (run 'cd frontend && npm run dev')")

    print(f"\n{BOLD}{CYAN}[3/3] Launching SPECTAR Gateway Server (Press Ctrl+C to stop)...{RESET}")
    print(f"{BOLD}{GREEN}----------------------------------------------------------------------{RESET}")
    print(f"{BOLD}>>> SPECTAR Ground Control Station:  http://{host}:{port}/")
    print(f">>> SPECTAR Health Status Check:     http://{host}:{port}/health")
    print(f">>> SPECTAR REST API v1 Base:        http://{host}:{port}{settings.SPECTAR_API_PREFIX}")
    if debug:
        print(f">>> Interactive OpenAPI Swagger:     http://{host}:{port}/docs")
    print(f"{BOLD}{GREEN}----------------------------------------------------------------------{RESET}\n")

    import uvicorn
    try:
        uvicorn.run(
            "backend.app.main:app",
            host=host,
            port=port,
            reload=False,
            log_level=settings.SPECTAR_LOG_LEVEL.lower()
        )
    except KeyboardInterrupt:
        print(f"\n{BOLD}{YELLOW}[*] Graceful shutdown requested by operator. Releasing resources...{RESET}")
    finally:
        print(f"{BOLD}{GREEN}[+] SPECTAR shutdown complete. All sessions saved.{RESET}\n")


if __name__ == "__main__":
    main()
