from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from threading import RLock
from typing import Any, Callable
import traceback
import uuid

from app.core.event_bus import EventBus, event_bus


@dataclass
class TaskRecord:
    task_id: str
    name: str
    status: str = "QUEUED"
    created_at: str = field(
        default_factory=lambda: datetime.now().isoformat(timespec="seconds")
    )
    started_at: str = ""
    finished_at: str = ""
    result: Any = None
    error: str = ""


class BackgroundTaskQueue:
    """Central worker pool used by long-running modules."""

    def __init__(
        self,
        max_workers: int = 3,
        event_bus_instance: EventBus = event_bus,
    ) -> None:
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="inwestor-worker",
        )
        self._records: dict[str, TaskRecord] = {}
        self._futures: dict[str, Future] = {}
        self._lock = RLock()
        self._event_bus = event_bus_instance

    def submit(
        self,
        name: str,
        function: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> str:
        """Dodaje zadanie do kolejki i zwraca jego identyfikator."""

        task_id, _future = self.submit_with_future(
            name,
            function,
            *args,
            **kwargs,
        )
        return task_id

    def submit_with_future(
        self,
        name: str,
        function: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> tuple[str, Future]:
        """
        Dodaje zadanie do kolejki.

        Zwraca:
            tuple[str, Future]:
                identyfikator zadania oraz powiązany obiekt Future.
        """

        task_id = uuid.uuid4().hex[:12]
        record = TaskRecord(task_id=task_id, name=name)

        with self._lock:
            self._records[task_id] = record

        future = self._executor.submit(
            self._execute,
            task_id,
            function,
            args,
            kwargs,
        )

        with self._lock:
            self._futures[task_id] = future

        self._event_bus.publish(
            "task.queued",
            task_id=task_id,
            task_name=name,
        )

        return task_id, future

    def _execute(
        self,
        task_id: str,
        function: Callable[..., Any],
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
    ) -> Any:
        with self._lock:
            record = self._records[task_id]
            record.status = "RUNNING"
            record.started_at = datetime.now().isoformat(timespec="seconds")

        self._event_bus.publish(
            "task.started",
            task_id=task_id,
            task_name=record.name,
        )

        try:
            result = function(*args, **kwargs)
            with self._lock:
                record.status = "SUCCESS"
                record.result = result
                record.finished_at = datetime.now().isoformat(timespec="seconds")
            self._event_bus.publish(
                "task.finished",
                task_id=task_id,
                task_name=record.name,
                status="SUCCESS",
            )
            return result
        except Exception as exc:
            error = "".join(
                traceback.format_exception(type(exc), exc, exc.__traceback__)
            )
            with self._lock:
                record.status = "FAILED"
                record.error = error
                record.finished_at = datetime.now().isoformat(timespec="seconds")
            self._event_bus.publish(
                "task.finished",
                task_id=task_id,
                task_name=record.name,
                status="FAILED",
                error=str(exc),
            )
            raise

    def get(self, task_id: str) -> TaskRecord | None:
        with self._lock:
            return self._records.get(task_id)

    def list_records(self, limit: int = 100) -> list[TaskRecord]:
        with self._lock:
            records = list(self._records.values())
        records.sort(key=lambda item: item.created_at, reverse=True)
        return records[:limit]

    def is_busy(self) -> bool:
        return any(
            record.status in {"QUEUED", "RUNNING"}
            for record in self.list_records()
        )

    def shutdown(self, wait: bool = False) -> None:
        self._executor.shutdown(wait=wait, cancel_futures=False)


task_queue = BackgroundTaskQueue(max_workers=3)
