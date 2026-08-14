from __future__ import annotations

from threading import Thread
from typing import Any

from app.backend.automation import automation_run_full_update
from app.database.db import connect
from app.services.logging_service import log_exception


def run_startup_full_update() -> dict[str, Any]:
    connection = connect()
    try:
        return automation_run_full_update(connection)
    finally:
        connection.close()


def _startup_worker() -> None:
    try:
        run_startup_full_update()
    except RuntimeError:
        return
    except Exception as exc:
        log_exception("Automatyczna aktualizacja po starcie Web", exc)


def start_startup_full_update() -> Thread:
    thread = Thread(
        target=_startup_worker,
        name="inwestor-startup-full-update",
        daemon=True,
    )
    thread.start()
    return thread
