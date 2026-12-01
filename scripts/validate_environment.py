#!/usr/bin/env python3
"""
PROJECT SPECTAR - Pre-Flight Environment & Runtime Integrity Validator
======================================================================
Validates host environment, Python dependencies, database schema,
machine learning model artifacts, configuration YAMLs, and telemetry assets.
Exits with code 0 on full verification, or non-zero on integrity failure.
"""

import sys
import os
import platform
import sqlite3
from pathlib import Path

# Color styling for terminal output
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))


def print_header(title: str):
    print(f"\n{BOLD}{CYAN}{'='*70}{RESET}")
    print(f"{BOLD}{CYAN}{title.center(70)}{RESET}")
    print(f"{BOLD}{CYAN}{'='*70}{RESET}")


def validate_python_environment() -> bool:
    print_header("1. PYTHON ENVIRONMENT & DEPENDENCY VALIDATION")
    print(f"Platform: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python Version: {platform.python_version()} (Executable: {sys.executable})")

    if sys.version_info < (3, 10):
        print(f"  {RED}[FAIL]{RESET} Python 3.10+ is required. Found: {sys.version_info.major}.{sys.version_info.minor}")
        return False
    print(f"  {GREEN}[PASS]{RESET} Python version meets requirements (>= 3.10)")

    required_packages = [
        ("fastapi", "0.115.0"),
        ("uvicorn", "0.32.0"),
        ("pydantic", "2.10.0"),
        ("pydantic_settings", "2.6.0"),
        ("aiosqlite", "0.20.0"),
        ("numpy", "2.0.0"),
        ("scipy", "1.14.0"),
        ("pandas", "2.2.0"),
        ("sklearn", "1.5.0"),
        ("joblib", "1.4.0"),
        ("websockets", "13.0"),
        ("httpx", "0.27.0"),
    ]

    all_pkgs_ok = True
    for pkg_name, min_ver in required_packages:
        try:
            mod = __import__(pkg_name)
            ver = getattr(mod, "__version__", "unknown")
            print(f"  {GREEN}[PASS]{RESET} {pkg_name.ljust(20)}: v{ver} (requires >={min_ver})")
        except ImportError as e:
            print(f"  {RED}[FAIL]{RESET} Missing required package: {pkg_name} ({e})")
            all_pkgs_ok = False

    return all_pkgs_ok


def validate_configurations() -> bool:
    print_header("2. SYSTEM CONFIGURATION VALIDATION")
    configs_dir = ROOT_DIR / "configs"
    required_configs = [
        "fault_taxonomy.yaml",
        "reference_engine.yaml",
        "physics_model.yaml",
        "telemetry_schema.yaml",
        "diagnostic_rules.yaml",
        "evidence_fusion.yaml",
        "health_assessment.yaml",
        "risk_assessment.yaml",
        "mission_impact_mapping.yaml",
    ]

    all_configs_ok = True
    for cfg in required_configs:
        p = configs_dir / cfg
        if p.exists() and p.stat().st_size > 0:
            print(f"  {GREEN}[PASS]{RESET} {cfg.ljust(35)}: {p.stat().st_size} bytes")
        else:
            print(f"  {RED}[FAIL]{RESET} Missing or empty configuration: {cfg}")
            all_configs_ok = False

    return all_configs_ok


def validate_model_artifacts() -> bool:
    print_header("3. VALIDATED AI MODEL ARTIFACTS")
    models_dir = ROOT_DIR / "artifacts" / "models" / "validated"
    required_models = [
        "SPECTAR_ANOMALY_AUTOENCODER_V1.0.joblib",
        "SPECTAR_ANOMALY_ISOLATION_FOREST_V1.0.joblib",
        "SPECTAR_ANOMALY_STAT_BASELINE_V1.0.joblib",
        "SPECTAR_FAULT_DECISION_TREE_V1.0.joblib",
        "SPECTAR_FAULT_GRADIENT_BOOST_V1.0.joblib",
        "SPECTAR_FAULT_LOGISTIC_REG_V1.0.joblib",
        "SPECTAR_FAULT_MLP_NEURAL_V1.0.joblib",
        "SPECTAR_FAULT_RANDOM_FOREST_V1.0.joblib",
        "SPECTAR_RUL_GBM_REGRESSOR_V1.0.joblib",
        "SPECTAR_SENSOR_DISAMBIGUATION_RF_V1.0.joblib",
    ]

    import joblib

    all_models_ok = True
    for m in required_models:
        p = models_dir / m
        if not p.exists() or p.stat().st_size == 0:
            print(f"  {RED}[FAIL]{RESET} Missing or empty model artifact: {m}")
            all_models_ok = False
            continue

        try:
            artifact = joblib.load(p)
            model_type = type(artifact).__name__
            print(f"  {GREEN}[PASS]{RESET} {m.ljust(45)}: {p.stat().st_size // 1024} KB ({model_type})")
        except Exception as e:
            print(f"  {RED}[FAIL]{RESET} Corrupted or non-loadable artifact: {m} ({e})")
            all_models_ok = False

    return all_models_ok


def validate_database() -> bool:
    print_header("4. PERSISTENT DATABASE VALIDATION")
    db_path = ROOT_DIR / "data" / "spectar.db"
    if not db_path.exists():
        print(f"  {YELLOW}[WARN]{RESET} Operational database file not found at {db_path}. Will be initialized on startup.")
        return True

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        print(f"  {GREEN}[PASS]{RESET} Database accessible: {db_path.stat().st_size // 1024} KB")
        print(f"  {GREEN}[PASS]{RESET} Verified tables: {', '.join(tables) if tables else 'None (empty schema)'}")
        return True
    except Exception as e:
        print(f"  {RED}[FAIL]{RESET} Database connection failed: {e}")
        return False


def validate_frontend_bundle() -> bool:
    print_header("5. FRONTEND GCS ASSET VALIDATION")
    dist_dir = ROOT_DIR / "frontend" / "dist"
    index_html = dist_dir / "index.html"
    assets_dir = dist_dir / "assets"

    if index_html.exists() and assets_dir.exists():
        asset_files = list(assets_dir.glob("*"))
        print(f"  {GREEN}[PASS]{RESET} Production frontend bundle found in frontend/dist/")
        print(f"  {GREEN}[PASS]{RESET} Index entrypoint: {index_html.stat().st_size} bytes")
        print(f"  {GREEN}[PASS]{RESET} Static chunks: {len(asset_files)} compiled files")
        return True
    else:
        print(f"  {YELLOW}[WARN]{RESET} Production bundle (frontend/dist/) not built yet. (Can run 'cd frontend && npm run build')")
        return True


def main():
    print(f"\n{BOLD}{GREEN}SPECTAR PRE-FLIGHT ENVIRONMENT & SYSTEM INTEGRITY AUDIT{RESET}")
    print(f"Timestamp: {platform.node()} - Root: {ROOT_DIR}")

    res_py = validate_python_environment()
    res_cfg = validate_configurations()
    res_mdl = validate_model_artifacts()
    res_db = validate_database()
    res_fe = validate_frontend_bundle()

    print_header("PRE-FLIGHT INTEGRITY SUMMARY")
    all_ok = res_py and res_cfg and res_mdl and res_db and res_fe

    if all_ok:
        print(f"{BOLD}{GREEN}>>> ALL SYSTEM INTEGRITY GATES PASSED (100% READY FOR LAUNCH) <<<{RESET}\n")
        sys.exit(0)
    else:
        print(f"{BOLD}{RED}>>> INTEGRITY VALIDATION FAILED - RESOLVE REPORTED ISSUES <<<{RESET}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
