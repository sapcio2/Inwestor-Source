from __future__ import annotations

from typing import Any
import sqlite3
from threading import Lock

from app.services.automation import WEB_TASKS, get_settings, run_full_update

# RC1.13.0c — one canonical Web full-update at a time per backend process.
_FULL_UPDATE_LOCK = Lock()


def automation_full_update_running() -> bool:
    """Process-local guard used by lightweight scheduled jobs."""
    return _FULL_UPDATE_LOCK.locked()


def _row_to_dict(row: Any) -> dict[str, Any]:
    if row is None:
        return {}
    try:
        return dict(row)
    except Exception:
        return {}


def _web_policy() -> dict[str, Any]:
    return {
        "xtb_import": "MANUAL_WEB",
        "full_update_includes_xtb": False,
        "startup_update": "SCHEDULED_03_00",
        "startup_execution": "SCHEDULER_THREAD",
        "full_update_schedule": "03:00 Europe/Warsaw",
        "quotes_schedule": "GPW 09:00–17:10 / USA 15:30–22:00 / co 15 min / pn–pt",
    }


def automation_settings(connection: sqlite3.Connection) -> dict[str, Any]:
    return {
        "settings": dict(get_settings(connection)),
        "tasks": list(WEB_TASKS),
        "web_policy": _web_policy(),
    }


def reconcile_stale_automation_runs(connection: sqlite3.Connection) -> int:
    """Close historical RUNNING rows superseded by a newer automation run."""
    newest = connection.execute(
        "SELECT MAX(id) AS id FROM automation_runs"
    ).fetchone()
    newest_id = int(newest["id"] or 0) if newest is not None else 0
    if newest_id <= 0:
        return 0

    cursor = connection.execute(
        "UPDATE automation_runs "
        "SET status='INTERRUPTED', "
        "finished_at=COALESCE(finished_at, started_at), "
        "summary=CASE WHEN COALESCE(summary,'')='' "
        "THEN 'Historyczny RUNNING domknięty przez runtime reconciliation.' "
        "ELSE summary END "
        "WHERE status='RUNNING' AND id < ?",
        (newest_id,),
    )
    changed = max(0, int(cursor.rowcount or 0))
    if changed:
        connection.commit()
    return changed


def automation_status(connection: sqlite3.Connection) -> dict[str, Any]:
    """Return canonical state after reconciling superseded RUNNING rows."""
    reconcile_stale_automation_runs(connection)
    latest = connection.execute(
        "SELECT id,started_at,status,mode,summary,duration_seconds,finished_at "
        "FROM automation_runs ORDER BY id DESC LIMIT 1"
    ).fetchone()

    active_run = None
    if latest is not None and str(latest["status"] or "").upper() == "RUNNING":
        active_run = latest

    stale_rows = connection.execute(
        "SELECT id,started_at,status,mode,summary,duration_seconds,finished_at "
        "FROM automation_runs "
        "WHERE status='RUNNING' "
        "AND id < COALESCE((SELECT MAX(id) FROM automation_runs), id) "
        "ORDER BY id DESC LIMIT 20"
    ).fetchall()

    return {
        "running": active_run is not None or _FULL_UPDATE_LOCK.locked(),
        "active_run": _row_to_dict(active_run) if active_run is not None else None,
        "latest_run": _row_to_dict(latest) if latest is not None else None,
        "stale_run_count": len(stale_rows),
        "stale_runs": [_row_to_dict(row) for row in stale_rows],
        "settings": dict(get_settings(connection)),
        "tasks": list(WEB_TASKS),
        "web_policy": _web_policy(),
    }


def automation_recent_runs(connection: sqlite3.Connection, *, limit: int = 20) -> dict[str, Any]:
    selected_limit = max(1, min(int(limit), 100))
    rows = connection.execute(
        "SELECT id,started_at,finished_at,status,mode,summary,duration_seconds "
        "FROM automation_runs ORDER BY id DESC LIMIT ?",
        (selected_limit,),
    ).fetchall()
    items = [_row_to_dict(row) for row in rows]
    return {"items": items, "total": len(items)}


def automation_run_details(connection: sqlite3.Connection, *, run_id: int) -> dict[str, Any]:
    run = connection.execute(
        "SELECT id,started_at,finished_at,status,mode,summary,duration_seconds "
        "FROM automation_runs WHERE id=?",
        (int(run_id),),
    ).fetchone()
    if run is None:
        raise ValueError("Nie znaleziono uruchomienia automatyzacji.")
    tasks = connection.execute(
        "SELECT id,run_id,task_name,started_at,finished_at,status,processed_count,"
        "message,error,duration_seconds FROM automation_tasks WHERE run_id=? ORDER BY id",
        (int(run_id),),
    ).fetchall()
    return {"run": _row_to_dict(run), "tasks": [_row_to_dict(row) for row in tasks]}


def automation_run_full_update(connection: sqlite3.Connection) -> dict[str, Any]:
    # Web policy: XTB is uploaded manually as original XLSX/CSV through /imports/xtb.
    if not _FULL_UPDATE_LOCK.acquire(blocking=False):
        raise RuntimeError("Pełna aktualizacja już trwa.")
    try:
        return run_full_update(connection, include_xtb=False)
    finally:
        _FULL_UPDATE_LOCK.release()
