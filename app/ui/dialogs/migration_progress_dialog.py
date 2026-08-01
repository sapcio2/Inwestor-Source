from __future__ import annotations

from queue import Empty, Queue
import tkinter as tk
from tkinter import ttk

from app.core.background_task_mixin import BackgroundTaskMixin
from app.services.migration_wizard import (
    MigrationWizard,
    WizardEvent,
    WizardState,
)


class MigrationProgressDialog(BackgroundTaskMixin, tk.Toplevel):
    EVENT_POLL_MS = 80

    def __init__(self, parent, *, wizard: MigrationWizard) -> None:
        tk.Toplevel.__init__(self, parent)
        self._init_background_tasks()

        self.wizard = wizard
        self.result: WizardState | None = None
        self.error: Exception | None = None
        self._events: Queue[WizardEvent] = Queue()
        self._event_poll_after_id: str | None = None
        self._started = False
        self._finished = False

        self.title("Przywracanie profilu")
        self.geometry("700x520")
        self.minsize(620, 440)
        self.transient(parent)

        self.status_var = tk.StringVar(value="Przygotowanie operacji…")
        self.step_var = tk.StringVar(value="CREATED")

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._close_requested)
        self.update_idletasks()
        self._center_over_parent(parent)

        self.wizard.progress_callback = self._capture_event
        self._schedule_event_poll()
        self.after(100, self._start_restore)

    def _build(self) -> None:
        container = ttk.Frame(self, padding=18)
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text="Przywracanie i migracja profilu",
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            container,
            text="Operacja działa w tle. Nie zamykaj aplikacji do czasu zakończenia.",
            style="Muted.TLabel",
            wraplength=650,
            justify="left",
        ).pack(anchor="w", pady=(4, 14))

        status_box = ttk.LabelFrame(container, text="Aktualny etap", padding=12)
        status_box.pack(fill="x")

        ttk.Label(
            status_box,
            textvariable=self.step_var,
            style="Metric.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            status_box,
            textvariable=self.status_var,
            wraplength=620,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        self.progress = ttk.Progressbar(status_box, mode="indeterminate")
        self.progress.pack(fill="x", pady=(10, 0))

        events_box = ttk.LabelFrame(container, text="Przebieg operacji", padding=12)
        events_box.pack(fill="both", expand=True, pady=(12, 0))

        body = ttk.Frame(events_box)
        body.pack(fill="both", expand=True)

        self.events_list = tk.Listbox(body, exportselection=False, height=12)
        scrollbar = ttk.Scrollbar(
            body,
            orient="vertical",
            command=self.events_list.yview,
        )
        self.events_list.configure(yscrollcommand=scrollbar.set)
        self.events_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=(16, 0))

        self.close_button = ttk.Button(
            actions,
            text="Operacja w toku…",
            command=self._close_requested,
            state="disabled",
        )
        self.close_button.pack(side="right")

    def _start_restore(self) -> None:
        if self._started:
            return

        self._started = True
        self.progress.start(12)

        self.run_background_task(
            name="migration-profile-restore",
            function=self.wizard.execute,
            on_success=self._restore_success,
            on_error=self._restore_error,
        )

    def _capture_event(self, event: WizardEvent, _state: WizardState) -> None:
        self._events.put(event)

    def _schedule_event_poll(self) -> None:
        if self._finished and self._events.empty():
            return
        self._event_poll_after_id = self.after(
            self.EVENT_POLL_MS,
            self._poll_events,
        )

    def _poll_events(self) -> None:
        self._event_poll_after_id = None

        while True:
            try:
                event = self._events.get_nowait()
            except Empty:
                break
            self._render_event(event)

        self._schedule_event_poll()

    def _render_event(self, event: WizardEvent) -> None:
        self.step_var.set(event.step.value)
        self.status_var.set(event.message)

        prefix = {
            "PENDING": "•",
            "RUNNING": "↻",
            "SUCCESS": "✓",
            "ERROR": "✗",
        }.get(event.status.value, "•")

        self.events_list.insert(
            "end",
            f"{prefix} {event.created_at}  {event.step.value}: {event.message}",
        )
        self.events_list.see("end")

    def _restore_success(self, state: WizardState) -> None:
        self.result = state
        self._finish(
            message="Profil został przywrócony poprawnie.",
            button_text="Zamknij",
        )

    def _restore_error(self, error: Exception) -> None:
        self.error = error
        self._finish(
            message=f"Przywracanie nie powiodło się. {error}",
            button_text="Zamknij",
        )

    def _finish(self, *, message: str, button_text: str) -> None:
        self._finished = True
        self.progress.stop()
        self.status_var.set(message)
        self.close_button.configure(text=button_text, state="normal")
        self.close_button.focus_set()

    def _close_requested(self) -> None:
        if not self._finished:
            return
        self._cleanup()
        self.destroy()

    def _cleanup(self) -> None:
        if self._event_poll_after_id is not None:
            try:
                self.after_cancel(self._event_poll_after_id)
            except Exception:
                pass
            self._event_poll_after_id = None

        self.destroy_background_tasks()

    def show(self) -> WizardState | None:
        self.grab_set()
        self.wait_window()

        if self.error is not None:
            raise self.error

        return self.result

    def _center_over_parent(self, parent) -> None:
        try:
            parent.update_idletasks()
            width = self.winfo_width()
            height = self.winfo_height()
            x = parent.winfo_rootx() + max(
                0, (parent.winfo_width() - width) // 2
            )
            y = parent.winfo_rooty() + max(
                0, (parent.winfo_height() - height) // 2
            )
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass
