from __future__ import annotations

from concurrent.futures import Future
from typing import Any, Callable

from app.core.task_queue import task_queue


class BackgroundTaskMixin:
    """
    Wspólny mechanizm uruchamiania zadań w tle dla kontrolek Tkintera.

    Klasa korzystająca z mixina musi udostępniać metody Tkintera:
    - after(...)
    - after_cancel(...)
    - winfo_exists()

    Najważniejsze właściwości:
    - ciężkie zadanie wykonuje się w task_queue,
    - wynik trafia do GUI wyłącznie z głównego wątku Tkintera,
    - wynik starszego odświeżenia jest ignorowany,
    - zniszczony widget nie jest aktualizowany,
    - błędy są przekazywane do wskazanego callbacku.
    """

    _background_poll_interval_ms = 50

    def _init_background_tasks(self) -> None:
        """
        Inicjalizuje stan mixina.

        Metodę należy wywołać w __init__ widgetu po utworzeniu
        bazowej kontrolki Tkintera.
        """

        self._background_generation = 0
        self._background_poll_after_id: str | None = None
        self._background_future: Future | None = None
        self._background_task_id: str | None = None
        self._background_destroyed = False

    def run_background_task(
        self,
        *,
        name: str,
        function: Callable[..., Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None] | None = None,
        args: tuple[Any, ...] = (),
        kwargs: dict[str, Any] | None = None,
    ) -> str:
        """
        Uruchamia zadanie w centralnej kolejce.

        Każde nowe wywołanie zwiększa numer generacji. Dzięki temu
        zakończenie wcześniejszego zadania nie nadpisze nowszych danych.

        Zwraca identyfikator zadania z BackgroundTaskQueue.
        """

        self._ensure_background_state()

        if self._background_destroyed:
            raise RuntimeError(
                "Nie można uruchomić zadania dla zniszczonego widgetu."
            )

        self._background_generation += 1
        generation = self._background_generation

        self._cancel_background_poll()

        task_kwargs = kwargs or {}

        task_id, future = task_queue.submit_with_future(
            name,
            function,
            *args,
            **task_kwargs,
        )

        self._background_task_id = task_id
        self._background_future = future

        self._schedule_background_poll(
            generation=generation,
            future=future,
            on_success=on_success,
            on_error=on_error,
        )

        return task_id

    def invalidate_background_tasks(self) -> None:
        """
        Unieważnia aktualne zadanie z punktu widzenia interfejsu.

        Zadanie działające już w ThreadPoolExecutor może się dokończyć,
        ale jego wynik nie zostanie przekazany do widgetu.
        """

        self._ensure_background_state()

        self._background_generation += 1
        self._background_future = None
        self._background_task_id = None
        self._cancel_background_poll()

    def destroy_background_tasks(self) -> None:
        """
        Oznacza widget jako zniszczony i wyłącza dalsze callbacki GUI.

        Metodę należy wywołać przed destroy() widgetu albo z jego
        obsługi zdarzenia <Destroy>.
        """

        self._ensure_background_state()

        self._background_destroyed = True
        self.invalidate_background_tasks()

    @property
    def background_task_id(self) -> str | None:
        """Identyfikator ostatnio uruchomionego zadania."""

        self._ensure_background_state()
        return self._background_task_id

    @property
    def background_task_running(self) -> bool:
        """Informuje, czy ostatnie zadanie nadal trwa."""

        self._ensure_background_state()

        future = self._background_future
        return future is not None and not future.done()

    def _schedule_background_poll(
        self,
        *,
        generation: int,
        future: Future,
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None] | None,
    ) -> None:
        """Planuje kontrolę zakończenia Future w wątku GUI."""

        if not self._background_widget_exists():
            return

        self._background_poll_after_id = self.after(
            self._background_poll_interval_ms,
            lambda: self._poll_background_future(
                generation=generation,
                future=future,
                on_success=on_success,
                on_error=on_error,
            ),
        )

    def _poll_background_future(
        self,
        *,
        generation: int,
        future: Future,
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None] | None,
    ) -> None:
        """Sprawdza stan zadania i przekazuje wynik do GUI."""

        self._background_poll_after_id = None

        if not self._background_result_is_current(
            generation=generation,
            future=future,
        ):
            return

        if not future.done():
            self._schedule_background_poll(
                generation=generation,
                future=future,
                on_success=on_success,
                on_error=on_error,
            )
            return

        self._background_future = None
        self._background_task_id = None

        try:
            result = future.result()
        except Exception as exc:
            if on_error is not None:
                on_error(exc)
            return

        on_success(result)

    def _background_result_is_current(
        self,
        *,
        generation: int,
        future: Future,
    ) -> bool:
        """Sprawdza, czy wynik nadal należy do aktualnego odświeżenia."""

        if self._background_destroyed:
            return False

        if generation != self._background_generation:
            return False

        if future is not self._background_future:
            return False

        return self._background_widget_exists()

    def _background_widget_exists(self) -> bool:
        """Bezpiecznie sprawdza, czy kontrolka Tkintera nadal istnieje."""

        if self._background_destroyed:
            return False

        try:
            return bool(self.winfo_exists())
        except Exception:
            return False

    def _cancel_background_poll(self) -> None:
        """Anuluje oczekujące wywołanie after(), o ile jeszcze istnieje."""

        after_id = self._background_poll_after_id
        self._background_poll_after_id = None

        if after_id is None:
            return

        try:
            self.after_cancel(after_id)
        except Exception:
            # Widget może być już w trakcie niszczenia.
            pass

    def _ensure_background_state(self) -> None:
        """
        Zapewnia inicjalizację stanu.

        To zabezpieczenie nie zastępuje jawnego wywołania
        _init_background_tasks(), ale chroni przed trudnym do wykrycia
        AttributeError podczas migracji istniejących widgetów.
        """

        if not hasattr(self, "_background_generation"):
            self._init_background_tasks()
