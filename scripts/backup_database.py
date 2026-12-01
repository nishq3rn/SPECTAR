#!/usr/bin/env python3
"""
PROJECT SPECTAR - Online Database Backup Utility
================================================
Performs hot/online atomic backup of the SPECTAR SQLite database
using the SQLite Online Backup API. Safe for live concurrent execution.
"""

import sys
import os
import sqlite3
import hashlib
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DB = ROOT_DIR / "data" / "spectar.db"
BACKUP_DIR = ROOT_DIR / "data" / "backups"


def calculate_sha256(filepath: Path) -> str:
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def perform_backup(target_path: Path = None) -> Path:
    if not SOURCE_DB.exists():
        print(f"[ERROR] Source database not found at {SOURCE_DB}")
        sys.exit(1)

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    if target_path is None:
        timestamp_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        target_path = BACKUP_DIR / f"spectar_backup_{timestamp_str}.db"

    print(f"[*] Initiating SQLite online backup...")
    print(f"    Source: {SOURCE_DB}")
    print(f"    Destination: {target_path}")

    src_conn = sqlite3.connect(str(SOURCE_DB))
    dest_conn = sqlite3.connect(str(target_path))

    try:
        # Atomic online backup with page-by-page replication
        with dest_conn:
            src_conn.backup(dest_conn, pages=100, sleep=0.01)
        print("[*] Backup copy completed successfully.")
    finally:
        dest_conn.close()
        src_conn.close()

    # Integrity verification
    file_size_kb = target_path.stat().st_size / 1024
    checksum = calculate_sha256(target_path)

    # Verification query on target
    verify_conn = sqlite3.connect(str(target_path))
    cursor = verify_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
    table_count = cursor.fetchone()[0]
    cursor.execute("PRAGMA integrity_check;")
    integrity = cursor.fetchone()[0]
    verify_conn.close()

    if integrity != "ok":
        print(f"[FAIL] Backup integrity check failed: {integrity}")
        sys.exit(1)

    print(f"[+] Backup verified successfully:")
    print(f"    Size: {file_size_kb:.2f} KB")
    print(f"    Tables: {table_count}")
    print(f"    Integrity: {integrity.upper()}")
    print(f"    SHA-256: {checksum}")

    return target_path


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    perform_backup(dest)
