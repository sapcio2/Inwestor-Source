from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from threading import Event, Thread
import time as time_module
from typing import Callable
from zoneinfo import ZoneInfo

from app.backend.automation import automation_full_update_running, automation_run_full_update, record_scheduled_quote_run
from app.backend.market_data import refresh_market_data
from app.database.db import connect
from app.services.logging_service import log_exception

WARSAW = ZoneInfo("Europe/Warsaw")
POLL_SECONDS = 30.0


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

    def start(self) -> Thread:
        if self._thread is not None and self._thread.is_alive():
            return self._thread
        self._stop.clear()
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

    def _prune_slots(self, now: datetime) -> None:
        # Slot IDs contain dates; retaining only a small rolling set is enough.
        if len(self._completed_slots) > 256:
            self._completed_slots = set(sorted(self._completed_slots)[-128:])

    def _worker(self) -> None:
        while not self._stop.is_set():
            self.tick()
            self._stop.wait(self._poll_seconds)


def start_scheduled_automation() -> ScheduledAutomation:
    scheduler = ScheduledAutomation()
    scheduler.start()
    return scheduler
