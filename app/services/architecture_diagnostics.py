from __future__ import annotations

from pathlib import Path
import importlib
import sqlite3
import sys
import time
from typing import Any

from app.api.internal import InwestorAPI
from app.config import DB_PATH, PROGRAM_DIR
from app.plugins.registry import plugin_registry


def run_architecture_checks(connection: sqlite3.Connection) -> dict[str, Any]:
    checks: list[dict[str, str]] = []

    def check(name: str, function):
        started = time.perf_counter()
        try:
            details = function()
            checks.append(
                {
                    "name": name,
                    "status": "OK",
                    "details": str(details),
                    "duration_ms": f"{(time.perf_counter() - started) * 1000:.1f}",
                }
            )
        except Exception as exc:
            checks.append(
                {
                    "name": name,
                    "status": "BŁĄD",
                    "details": str(exc),
                    "duration_ms": f"{(time.perf_counter() - started) * 1000:.1f}",
                }
            )

    api = InwestorAPI(connection)

    check("Połączenie SQLite", lambda: api.health())
    check(
        "Plik bazy",
        lambda: f"{DB_PATH} ({DB_PATH.stat().st_size if DB_PATH.exists() else 0} B)",
    )
    check(
        "Rejestr wtyczek",
        lambda: f"{len(plugin_registry.list_plugins())} aktywnych definicji",
    )
    check(
        "Import modułów rdzenia",
        lambda: [
            importlib.import_module("app.core.event_bus").__name__,
            importlib.import_module("app.core.task_queue").__name__,
            importlib.import_module("app.api.internal").__name__,
        ],
    )
    check("Podsumowanie profilu", lambda: api.profile_summary())
    check("Podsumowanie portfela", lambda: api.portfolio_summary())

    passed = sum(1 for item in checks if item["status"] == "OK")
    return {
        "passed": passed,
        "failed": len(checks) - passed,
        "checks": checks,
    }
