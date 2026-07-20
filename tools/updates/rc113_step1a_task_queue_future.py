"""
RC1.13.1a

Rozszerza BackgroundTaskQueue o metodę submit_with_future(),
która zwraca jednocześnie identyfikator zadania i obiekt Future.

Dotychczasowa metoda submit() zachowuje swoje API i nadal
zwraca wyłącznie task_id.
"""

from __future__ import annotations

import py_compile
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

TARGET = ROOT / "app/core/task_queue.py"
BACKUP_DIR = ROOT / "tools/backups"
BACKUP = BACKUP_DIR / "task_queue_before_rc113_step1a.py"


OLD_SUBMIT = '''    def submit(
        self,
        name: str,
        function: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> str:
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

        event_bus.publish(
            "task.queued",
            task_id=task_id,
            task_name=name,
        )
        return task_id
'''


NEW_SUBMIT = '''    def submit(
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

        event_bus.publish(
            "task.queued",
            task_id=task_id,
            task_name=name,
        )

        return task_id, future
'''


def create_backup() -> None:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TARGET, BACKUP)
    print(f"Backup: {BACKUP.relative_to(ROOT)}")


def update_file() -> None:
    text = TARGET.read_text(encoding="utf-8")

    if "def submit_with_future(" in text:
        raise RuntimeError(
            "Metoda submit_with_future() już istnieje. "
            "Aktualizacja nie została wykonana ponownie."
        )

    count = text.count(OLD_SUBMIT)

    if count != 1:
        raise RuntimeError(
            "Nie znaleziono dokładnie jednej oczekiwanej "
            f"implementacji submit(). Znaleziono: {count}"
        )

    text = text.replace(OLD_SUBMIT, NEW_SUBMIT, 1)
    TARGET.write_text(text, encoding="utf-8")

    print(f"Zmieniono: {TARGET.relative_to(ROOT)}")


def validate_source() -> None:
    text = TARGET.read_text(encoding="utf-8")

    required = (
        "def submit_with_future(",
        "tuple[str, Future]",
        "task_id, _future = self.submit_with_future(",
        "return task_id, future",
    )

    missing = [item for item in required if item not in text]

    if missing:
        raise RuntimeError(
            "Brakuje wymaganych elementów:\n- "
            + "\n- ".join(missing)
        )

    print("Kontrola kodu źródłowego: OK")


def compile_test() -> None:
    py_compile.compile(str(TARGET), doraise=True)
    print("Kompilacja task_queue.py: OK")


def runtime_test() -> None:
    from app.core.task_queue import BackgroundTaskQueue

    queue = BackgroundTaskQueue(max_workers=1)

    try:
        old_task_id = queue.submit(
            "RC1.13.1a test starego API",
            lambda: 21,
        )

        if not isinstance(old_task_id, str):
            raise RuntimeError(
                "submit() nie zwrócił identyfikatora tekstowego."
            )

        new_task_id, future = queue.submit_with_future(
            "RC1.13.1a test nowego API",
            lambda value: value * 2,
            21,
        )

        if not isinstance(new_task_id, str):
            raise RuntimeError(
                "submit_with_future() nie zwrócił "
                "identyfikatora tekstowego."
            )

        result = future.result(timeout=5)

        if result != 42:
            raise RuntimeError(
                f"Niepoprawny wynik Future: {result}"
            )

        record = queue.get(new_task_id)

        if record is None:
            raise RuntimeError(
                "Brak TaskRecord dla nowego zadania."
            )

        if record.status != "SUCCESS":
            raise RuntimeError(
                f"Niepoprawny status zadania: {record.status}"
            )

        if record.result != 42:
            raise RuntimeError(
                f"Niepoprawny wynik w TaskRecord: {record.result}"
            )

        print("Test starego submit(): OK")
        print("Test submit_with_future(): OK")
        print("Test TaskRecord: OK")

    finally:
        queue.shutdown(wait=True)


def import_test() -> None:
    from app.core.task_queue import (
        BackgroundTaskQueue,
        TaskRecord,
        task_queue,
    )

    objects = (
        BackgroundTaskQueue,
        TaskRecord,
        task_queue,
    )

    if any(item is None for item in objects):
        raise RuntimeError("Niepoprawny import task_queue.")

    print("Test importów: OK")


def main() -> None:
    if not TARGET.exists():
        raise FileNotFoundError(TARGET)

    create_backup()
    update_file()
    validate_source()
    compile_test()
    runtime_test()
    import_test()

    print()
    print("RC1.13.1a zakończony pomyślnie.")
    print("submit() zachowuje dotychczasowe API.")
    print(
        "submit_with_future() zwraca teraz "
        "(task_id, Future)."
    )


if __name__ == "__main__":
    main()
