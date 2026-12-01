#!/usr/bin/env python3
"""
PROJECT SPECTAR - Database Disaster Recovery & Restore Utility
==============================================================
Restores operational database from a verified backup snapshot.
Performs pre-restore backup of the target database before replacement.
"""

import sys
import os
import sqlite3
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TARGET_DB = ROOT_DIR / "data" / "spectar.db"
BACKUP_DIR = ROOT_DIR / "data" / "backups"


def restore_database(backup_file: Path) -> bool:
    if not backup_file.exists():
        print(f"[ERROR] Specified backup file does not exist: {backup_file}")
        sys.exit(1)

    print(f"[*] Validating backup candidate: {backup_file}")
    try:
        cand_conn = sqlite3.connect(str(backup_file))
        cursor = cand_conn.cursor()
        cursor.execute("PRAGMA integrity_check;")
        check_res = cursor.fetchone()[0]
        if check_res != "ok":
            print(f"[ERROR] Backup candidate failed integrity check: {check_res}")
            sys.exit(1)
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
        tables_count = cursor.fetchone()[0]
        cand_conn.close()
        print(f"[+] Candidate integrity verified: {tables_count} tables found.")
    except Exception as e:
        print(f"[ERROR] Candidate validation threw exception: {e}")
        sys.exit(1)

    # If target DB exists, create safety rollback copy
    if TARGET_DB.exists():
        safety_path = BACKUP_DIR / f"pre_restore_safety_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.db"
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        print(f"[*] Creating pre-restore rollback snapshot at: {safety_path}")
        shutil.copy2(TARGET_DB, safety_path)

    # Perform atomic restore
    print(f"[*] Restoring {backup_file} -> {TARGET_DB}...")
    shutil.copy2(backup_file, TARGET_DB)

    # Also remove any leftover WAL/SHM files to ensure clean mount
    wal_file = TARGET_DB.parent / f"{TARGET_DB.name}-wal"
    shm_file = TARGET_DB.parent / f"{TARGET_DB.name}-shm"
    if wal_file.exists():
        wal_file.unlink()
    if shm_file.exists():
        shm_file.unlink()

    # Final post-restore verification
    final_conn = sqlite3.connect(str(TARGET_DB))
    c = final_conn.cursor()
    c.execute("PRAGMA integrity_check;")
    post_check = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
    final_tables = c.fetchone()[0]
    final_conn.close()

    if post_check == "ok":
        print(f"[SUCCESS] Database restore complete and verified. Active tables: {final_tables}")
        return True
    else:
        print(f"[CRITICAL] Post-restore check failed: {post_check}")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        # If no argument, find latest backup in BACKUP_DIR
        backups = sorted(BACKUP_DIR.glob("spectar_backup_*.db"))
        if not backups:
            print(f"Usage: python3 scripts/restore_database.py <path_to_backup.db>")
            print(f"No existing backups found in {BACKUP_DIR}")
            sys.exit(1)
        backup_src = backups[-1]
        print(f"[*] No file specified. Defaulting to latest backup: {backup_src.name}")
    else:
        backup_src = Path(sys.argv[1])

    restore_database(backup_src)
