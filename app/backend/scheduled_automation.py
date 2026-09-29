from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from threading import Event, Lock, Thread
import time as time_module
from typing import Callable
from zoneinfo import ZoneInfo

from app.backend.automation import automation_full_update_running, automation_run_full_update, record_scheduled_quote_run
from app.backend.market_data import refresh_market_data
from app.database.db import connect
from app.services.logging_service import log_exception

WARSAW = ZoneInfo("Europe/Warsaw")
POLL_SECONDS = 30.0
REPORT_WATCH_MINUTES = 15
_SCHEDULER_STARTED_AT: datetime | None = None


def scheduler_runtime_started_at() -> datetime | None:
    """Return process-local scheduler start time for freshness assessment."""
    return _SCHEDULER_STARTED_AT



@dataclass(frozen=True)
class ScheduleAction:
    kind: str
    scope: str = ""
    slot: str = ""


def _in_window(value: time, start: time, end: time) -> bool:
    return start <= value <= end


def scheduled_actions(now: datetime) -> list[ScheduleAction]:
    local = now.astimezone(WARSAW)
    actions: list[ScheduleAction] = []

    # One daily full update. A slot key prevents duplicate execution while the
    # scheduler polls around 03:00.
    if local.hour == 3 and local.minute == 0:
        actions.append(ScheduleAction("FULL", slot=f"FULL:{local.date().isoformat()}"))

    # Quote refreshes are intentionally lightweight and only run Mon-Fri.
    if local.weekday() < 5 and local.minute % 15 == 0:
        clock = local.time().replace(tzinfo=None)
        stamp = local.strftime("%Y-%m-%dT%H:%M")
        if _in_window(clock, time(9, 0), time(17, 10)):
            actions.append(ScheduleAction("QUOTES", "GPW", f"GPW:{stamp}"))
        if _in_window(clock, time(15, 30), time(22, 0)):
            actions.append(ScheduleAction("QUOTES", "USA", f"USA:{stamp}"))

    # HA10 Report Watcher: publication detection is lightweight and independent
    # from FULL. Run every quarter-hour, every day, while the backend is alive.
    # A separate immediate startup run is triggered by ScheduledAutomation.start().
    if local.minute % REPORT_WATCH_MINUTES == 0:
        stamp = local.strftime("%Y-%m-%dT%H:%M")
        actions.append(ScheduleAction("REPORTS", "GPW", f"REPORTS:{stamp}"))
    return actions


class ScheduledAutomation:
    def __init__(
        self,
        *,
        now: Callable[[], datetime] | None = None,
        poll_seconds: float = POLL_SECONDS,
    ) -> None:
        self._now = now or (lambda: datetime.now(WARSAW))
        self._poll_seconds = float(poll_seconds)
        self._stop = Event()
        self._thread: Thread | None = None
        self._completed_slots: set[str] = set()
        self._report_watch_lock = Lock()
        self._startup_report_watch_pending = True

    def start(self) -> Thread:
        if self._thread is not None and self._thread.is_alive():
            return self._thread
        self._stop.clear()
        self._startup_report_watch_pending = True
        self._thread = Thread(target=self._worker, name="inwestor-scheduled-automation", daemon=True)
        self._thread.start()
        return self._thread

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def tick(self, now: datetime | None = None) -> list[ScheduleAction]:
        selected = now or self._now()
        executed: list[ScheduleAction] = []
        for action in scheduled_actions(selected):
            if action.slot in self._completed_slots:
                continue
            # Mark before execution so a failure cannot create a tight retry loop.
            self._completed_slots.add(action.slot)
            try:
                if action.kind == "FULL":
                    self._run_full()
                elif action.kind == "QUOTES":
                    self._run_quotes(action.scope, action.slot)
                elif action.kind == "REPORTS":
                    self._run_report_watch()
                executed.append(action)
            except RuntimeError:
                # A manual/full update may already own the canonical lock.
                continue
            except Exception as exc:
                log_exception(f"Scheduler Web: {action.kind} {action.scope}".strip(), exc)
        self._prune_slots(selected)
        return executed

    def _run_full(self) -> None:
        connection = connect()
        try:
            automation_run_full_update(connection)
        finally:
            connection.close()

    def _run_quotes(self, scope: str, slot: str) -> None:
        # Never mix a lightweight quote refresh with the canonical full update.
        if automation_full_update_running():
            raise RuntimeError("Pełna aktualizacja trwa.")
        connection = connect()
        try:
            settings = {
                row["key"]: row["value"]
                for row in connection.execute("SELECT key,value FROM automation_settings").fetchall()
            }
            if str(settings.get("auto_quotes", "1")).strip().lower() not in {"1", "true", "yes", "tak"}:
                return
            try:
                result = refresh_market_data(connection, scope=scope)
            except Exception as exc:
                record_scheduled_quote_run(connection, scope=scope, slot=slot, error=str(exc))
                raise
            record_scheduled_quote_run(connection, scope=scope, slot=slot, result=result)
        finally:
            connection.close()

    def _run_report_watch(self) -> dict:
        # Do not compete with the canonical FULL update. A missed slot is harmless:
        # the next quarter-hour (or the FULL run itself) performs detection again.
        if automation_full_update_running():
            raise RuntimeError("Pełna aktualizacja trwa.")
        if not self._report_watch_lock.acquire(blocking=False):
            raise RuntimeError("Sprawdzanie raportów już trwa.")
        connection = connect()
        try:
            from app.services.gpw_report_publication import detect_gpw_report_publications

            publication_result = detect_gpw_report_publications(connection)

            # REPORT_WATCH_METRICS_FIX1:
            # Keep empty quarter-hour watches lightweight.  Only a watch which
            # actually discovers a new publication triggers official metrics.
            detected = 0
            if isinstance(publication_result, dict):
                try:
                    detected = int(publication_result.get("detected", 0) or 0)
                except (TypeError, ValueError):
                    detected = 0

            if detected <= 0:
                return publication_result

            try:
                from app.services.gpw_report_metrics import (
                    refresh_gpw_official_report_metrics,
                )
                metrics_result = refresh_gpw_official_report_metrics(
                    connection,
                    lookback_days=21,
                )
            except Exception as exc:
                # Preserve the detected publication even if enrichment fails.
                metrics_result = {
                    "status": "partial",
                    "processed": 0,
                    "saved": 0,
                    "items": [],
                    "errors": [str(exc)],
                }

            if isinstance(publication_result, dict):
                result = dict(publication_result)
                result["official_report_metrics_update"] = metrics_result
                return result

            return publication_result
        finally:
            connection.close()
            self._report_watch_lock.release()

    def _run_startup_report_watch(self) -> None:
        if not self._startup_report_watch_pending:
            return
        self._startup_report_watch_pending = False
        try:
            self._run_report_watch()
        except RuntimeError:
            # FULL may own the process lock during startup. Restore the pending flag
            # so the worker retries on its next short poll instead of waiting 15 min.
            self._startup_report_watch_pending = True
        except Exception as exc:
            # Network/provider failure must never prevent backend startup. The normal
            # quarter-hour schedule will retry later.
            log_exception("Scheduler Web: REPORTS GPW startup", exc)

    def _prune_slots(self, now: datetime) -> None:
        # Slot IDs contain dates; retaining only a small rolling set is enough.
        if len(self._completed_slots) > 256:
            self._completed_slots = set(sorted(self._completed_slots)[-128:])

    def _worker(self) -> None:
        while not self._stop.is_set():
            self._run_startup_report_watch()
            self.tick()
            self._stop.wait(self._poll_seconds)


def start_scheduled_automation() -> ScheduledAutomation:
    global _SCHEDULER_STARTED_AT
    scheduler = ScheduledAutomation()
    _SCHEDULER_STARTED_AT = datetime.now(WARSAW)
    scheduler.start()
    return scheduler
