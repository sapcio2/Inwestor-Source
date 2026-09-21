from __future__ import annotations

import json

from typing import Any
import sqlite3
from threading import Lock
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

from app.services.automation import WEB_TASKS, get_settings, run_full_update
from app.backend.buy_signal_history import reconcile_buy_signal_history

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


WARSAW = ZoneInfo("Europe/Warsaw")

def _next_quarter_hour_in_window(local: datetime, start: time, end: time) -> datetime:
    day = local.date()
    if local.weekday() < 5:
        start_dt = datetime.combine(day, start, tzinfo=WARSAW)
        end_dt = datetime.combine(day, end, tzinfo=WARSAW)
        if local < start_dt:
            return start_dt
        if local < end_dt:
            minute = ((local.minute // 15) + 1) * 15
            candidate = local.replace(second=0, microsecond=0)
            if minute >= 60:
                candidate = candidate.replace(minute=0) + timedelta(hours=1)
            else:
                candidate = candidate.replace(minute=minute)
            if candidate <= end_dt:
                return candidate
    next_day = day + timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    return datetime.combine(next_day, start, tzinfo=WARSAW)

def _automation_operational_schedule(now: datetime | None = None) -> dict[str, Any]:
    local = (now or datetime.now(WARSAW)).astimezone(WARSAW)
    full = local.replace(hour=3, minute=0, second=0, microsecond=0)
    if full <= local:
        full += timedelta(days=1)
    gpw = _next_quarter_hour_in_window(local, time(9, 0), time(17, 10))
    usa = _next_quarter_hour_in_window(local, time(15, 30), time(22, 0))
    return {
        "scheduler_active": True,
        "timezone": "Europe/Warsaw",
        "next_full_update": full.isoformat(timespec="minutes"),
        "next_gpw_quotes": gpw.isoformat(timespec="minutes"),
        "next_usa_quotes": usa.isoformat(timespec="minutes"),
    }

def _scheduled_quotes_status(connection: sqlite3.Connection) -> dict[str, Any]:
    """Return persisted observability for automatic quote refreshes."""
    try:
        latest = connection.execute(
            "SELECT id,scope,slot,started_at,finished_at,status,targets,updated,"
            "failed_count,duration_ms,error FROM scheduled_quote_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        rows = connection.execute(
            "SELECT id,scope,slot,started_at,finished_at,status,targets,updated,"
            "failed_count,duration_ms,error FROM scheduled_quote_runs ORDER BY id DESC LIMIT 20"
        ).fetchall()
    except sqlite3.OperationalError:
        latest = None
        rows = []
    return {
        "latest": _row_to_dict(latest) if latest is not None else None,
        "items": [_row_to_dict(row) for row in rows],
        "total": len(rows),
    }


def record_scheduled_quote_run(
    connection: sqlite3.Connection, *, scope: str, slot: str, result: dict[str, Any] | None = None, error: str = ""
) -> dict[str, Any]:
    """Persist one scheduler quote execution without mixing it with FULL runs."""
    payload = dict(result or {})
    connection.execute(
        "CREATE TABLE IF NOT EXISTS scheduled_quote_runs ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL, slot TEXT NOT NULL UNIQUE,"
        "started_at TEXT NOT NULL, finished_at TEXT NOT NULL, status TEXT NOT NULL,"
        "targets INTEGER DEFAULT 0, updated INTEGER DEFAULT 0, failed_count INTEGER DEFAULT 0,"
        "duration_ms INTEGER DEFAULT 0, error TEXT DEFAULT '', failed_details TEXT DEFAULT '[]')"
    )
    columns = {str(row[1]) for row in connection.execute("PRAGMA table_info(scheduled_quote_runs)").fetchall()}
    if "failed_details" not in columns:
        connection.execute("ALTER TABLE scheduled_quote_runs ADD COLUMN failed_details TEXT DEFAULT '[]'")
    status = "FAILED" if error else ("PARTIAL" if int(payload.get("failed_count", 0) or 0) else "SUCCESS")
    connection.execute(
        "INSERT OR REPLACE INTO scheduled_quote_runs("
        "scope,slot,started_at,finished_at,status,targets,updated,failed_count,duration_ms,error,failed_details"
        ") VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            str(scope), str(slot), str(payload.get("started_at") or ""), str(payload.get("finished_at") or ""),
            status, int(payload.get("targets", 0) or 0), int(payload.get("updated", 0) or 0),
            int(payload.get("failed_count", 0) or 0), int(payload.get("duration_ms", 0) or 0), str(error or ""),
            json.dumps([str(item) for item in list(payload.get("failed") or [])], ensure_ascii=False),
        ),
    )
    connection.commit()
    if status in {"SUCCESS", "PARTIAL"}:
        reconcile_buy_signal_history(connection)
    return _scheduled_quotes_status(connection)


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
        "scheduled_quotes": _scheduled_quotes_status(connection),
        "operational_schedule": _automation_operational_schedule(),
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
        result = run_full_update(connection, include_xtb=False)
        reconcile_buy_signal_history(connection)
        return result
    finally:
        _FULL_UPDATE_LOCK.release()
