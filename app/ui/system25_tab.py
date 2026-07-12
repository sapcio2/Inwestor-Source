from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.event_bus import event_bus
from app.core.task_queue import task_queue
from app.database.db import connect, init_schema
from app.plugins.registry import plugin_registry
from app.services.architecture_diagnostics import run_architecture_checks
from app.services.logging_service import LOG_PATH, log_exception


class System25Tab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=14)
        self.connection = connection
        self.last_diagnostics = None
        self._build()
        event_bus.subscribe("task.finished", self._on_task_event)
        self.refresh()

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def _build(self):
        ttk.Label(
            self,
            text="System 2.5 — architektura i diagnostyka",
            style="Title.TLabel",
        ).pack(anchor="w", pady=(0, 10))

        ttk.Label(
            self,
            text=(
                "Ta wersja wprowadza centralną kolejkę zadań, rejestr wtyczek, "
                "wewnętrzne API i testy automatyczne. Moduły mogą być dalej "
                "rozwijane bez przebudowy całej aplikacji."
            ),
            wraplength=1100,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 10))

        ttk.Button(
            toolbar,
            text="Uruchom diagnostykę",
            command=self.start_diagnostics,
            style="Accent.TButton",
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Test kolejki zadań",
            command=self.queue_test,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Odśwież",
            command=self.refresh,
        ).pack(side="left", padx=3)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(
            toolbar,
            textvariable=self.status_var,
            style="Muted.TLabel",
        ).pack(side="left", padx=14)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 10))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("plugins", "Wtyczki"),
            ("tasks", "Zadania w pamięci"),
            ("running", "Aktywne zadania"),
            ("checks", "Testy OK"),
            ("failed", "Testy błędne"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=10)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            value = tk.StringVar(value="—")
            ttk.Label(box, textvariable=value, style="Metric.TLabel").pack()
            self.metrics[key] = value

        panes = ttk.Panedwindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)

        top = ttk.Panedwindow(panes, orient="horizontal")
        panes.add(top, weight=3)

        plugin_frame = ttk.Frame(top)
        top.add(plugin_frame, weight=2)
        ttk.Label(
            plugin_frame,
            text="Rejestr wtyczek",
            font=("DejaVu Sans", 11, "bold"),
        ).pack(anchor="w")
        self.plugins_tree = ttk.Treeview(
            plugin_frame,
            columns=("id", "name", "category", "version", "enabled", "description"),
            show="headings",
        )
        for column, heading, width in [
            ("id", "ID", 150),
            ("name", "Nazwa", 180),
            ("category", "Kategoria", 100),
            ("version", "Wersja", 65),
            ("enabled", "Aktywna", 65),
            ("description", "Opis", 360),
        ]:
            self.plugins_tree.heading(column, text=heading)
            self.plugins_tree.column(column, width=width, anchor="center")
        self.plugins_tree.pack(fill="both", expand=True, pady=4)

        task_frame = ttk.Frame(top)
        top.add(task_frame, weight=2)
        ttk.Label(
            task_frame,
            text="Kolejka zadań",
            font=("DejaVu Sans", 11, "bold"),
        ).pack(anchor="w")
        self.tasks_tree = ttk.Treeview(
            task_frame,
            columns=("id", "name", "status", "created", "finished"),
            show="headings",
        )
        for column, heading, width in [
            ("id", "ID", 100),
            ("name", "Zadanie", 180),
            ("status", "Status", 90),
            ("created", "Utworzono", 140),
            ("finished", "Zakończono", 140),
        ]:
            self.tasks_tree.heading(column, text=heading)
            self.tasks_tree.column(column, width=width, anchor="center")
        self.tasks_tree.pack(fill="both", expand=True, pady=4)

        checks_frame = ttk.Frame(panes)
        panes.add(checks_frame, weight=2)
        ttk.Label(
            checks_frame,
            text="Wyniki diagnostyki",
            font=("DejaVu Sans", 11, "bold"),
        ).pack(anchor="w")
        self.checks_tree = ttk.Treeview(
            checks_frame,
            columns=("name", "status", "duration", "details"),
            show="headings",
            height=10,
        )
        for column, heading, width in [
            ("name", "Test", 220),
            ("status", "Status", 90),
            ("duration", "Czas ms", 80),
            ("details", "Szczegóły", 750),
        ]:
            self.checks_tree.heading(column, text=heading)
            self.checks_tree.column(column, width=width, anchor="center")
        self.checks_tree.tag_configure("OK", background="#d9ead3")
        self.checks_tree.tag_configure("BŁĄD", background="#f4cccc")
        self.checks_tree.pack(fill="both", expand=True, pady=4)

    def queue_test(self):
        def sample_job():
            import time
            time.sleep(0.8)
            return {"message": "Kolejka działa poprawnie"}

        task_id = task_queue.submit(
            "Test kolejki Inwestor 2.5",
            sample_job,
        )
        self.status_var.set(f"Uruchomiono zadanie {task_id}")
        self.refresh()

    def start_diagnostics(self):
        self.ensure_connection()

        def work():
            connection = connect()
            init_schema(connection)
            try:
                return run_architecture_checks(connection)
            finally:
                connection.close()

        task_id = task_queue.submit(
            "Diagnostyka architektury",
            work,
        )
        self.status_var.set(f"Diagnostyka: {task_id}")
        self.after(250, lambda: self._poll_diagnostics(task_id))

    def _poll_diagnostics(self, task_id):
        record = task_queue.get(task_id)
        if record is None or record.status in {"QUEUED", "RUNNING"}:
            self.after(250, lambda: self._poll_diagnostics(task_id))
            return

        if record.status == "FAILED":
            log_exception(
                "Diagnostyka architektury",
                RuntimeError(record.error),
            )
            messagebox.showerror(
                "System 2.5",
                f"Diagnostyka nie powiodła się.\n\nLog:\n{LOG_PATH}",
            )
        else:
            self.last_diagnostics = record.result
            self.status_var.set(
                f"Diagnostyka: {record.result['passed']} OK, "
                f"{record.result['failed']} błędów"
            )
        self.refresh()

    def _on_task_event(self, event):
        try:
            self.after(0, self.refresh)
        except Exception:
            pass

    def refresh(self):
        plugins = plugin_registry.list_plugins()
        records = task_queue.list_records()

        self.metrics["plugins"].set(str(len(plugins)))
        self.metrics["tasks"].set(str(len(records)))
        self.metrics["running"].set(
            str(sum(1 for item in records if item.status in {"QUEUED", "RUNNING"}))
        )

        if self.last_diagnostics:
            self.metrics["checks"].set(str(self.last_diagnostics["passed"]))
            self.metrics["failed"].set(str(self.last_diagnostics["failed"]))
        else:
            self.metrics["checks"].set("—")
            self.metrics["failed"].set("—")

        self.plugins_tree.delete(*self.plugins_tree.get_children())
        for item in plugins:
            self.plugins_tree.insert(
                "",
                "end",
                values=(
                    item.plugin_id,
                    item.name,
                    item.category,
                    item.version,
                    "tak" if item.enabled else "nie",
                    item.description,
                ),
            )

        self.tasks_tree.delete(*self.tasks_tree.get_children())
        for item in records:
            self.tasks_tree.insert(
                "",
                "end",
                values=(
                    item.task_id,
                    item.name,
                    item.status,
                    item.created_at,
                    item.finished_at or "—",
                ),
            )

        self.checks_tree.delete(*self.checks_tree.get_children())
        if self.last_diagnostics:
            for item in self.last_diagnostics["checks"]:
                self.checks_tree.insert(
                    "",
                    "end",
                    tags=(item["status"],),
                    values=(
                        item["name"],
                        item["status"],
                        item["duration_ms"],
                        item["details"],
                    ),
                )
