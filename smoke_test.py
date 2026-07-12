#!/usr/bin/env python3
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from app.config import ensure_user_directories, DB_PATH
from app.database.db import connect, init_schema
from app.database.migrations import TARGET_SCHEMA_VERSION
from app.plugins.registry import register_builtin_plugins, plugin_registry
from app.api.internal import InwestorAPI

def main():
    ensure_user_directories()
    register_builtin_plugins()
    conn = connect()
    init_schema(conn)
    conn.execute("SELECT 1").fetchone()

    row = conn.execute(
        "SELECT COALESCE(MAX(version),0) AS version FROM schema_migrations"
    ).fetchone()
    version = int(row["version"])

    required = [
        "trades",
        "quotes",
        "scanner_results",
        "fundamentals",
        "alerts",
        "automation_runs",
        "generated_reports",
        "ike_settings",
        "app_settings",
    ]
    tables = {
        row["name"]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    missing = [name for name in required if name not in tables]

    print(f"Połączenie SQLite: OK")
    print(f"Baza: {DB_PATH}")
    print(f"Schemat: {version}/{TARGET_SCHEMA_VERSION}")
    print(f"Brakujące tabele: {missing or 'brak'}")
    api = InwestorAPI(conn)
    health = api.health()
    print(f"Wtyczki: {health['plugins']}")
    conn.close()

    if version < TARGET_SCHEMA_VERSION or missing:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
