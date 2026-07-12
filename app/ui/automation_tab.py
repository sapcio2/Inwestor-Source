from __future__ import annotations

import json
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.services.automation import (
    get_settings,
    quality_issues,
    recent_runs,
    run_full_update,
    run_quality_checks,
    run_tasks,
    set_setting,
)
from app.services.logging_service import LOG_PATH, log_exception


class AutomationSettingsDialog(tk.Toplevel):
    BOOLEAN_FIELDS = [
        ("auto_backup", "Backup bazy"),
        ("auto_import_xtb", "Import nowych plików XTB"),
        ("auto_quotes", "Aktualizacja notowań"),
        ("auto_scanner", "Skaner rynku"),
        ("auto_fundamentals", "Fundamenty — wolniejsze"),
        ("auto_combined_scores", "Ranking łączny"),
        ("auto_alerts", "Przeliczanie alertów"),
        ("auto_quality_check", "Kontrola jakości danych"),
        ("auto_events", "Kalendarz i dywidendy — wolniejsze"),
        ("auto_report", "Raport dzienny"),
    ]

    def __init__(self, parent, connection):
        super().__init__(parent)
        self.connection = connection
        self.result = False
        self.title("Ustawienia automatyzacji")
        self.resizable(False, False)

        settings = get_settings(connection)
        self.boolean_vars = {}

        for index, (key, label) in enumerate(self.BOOLEAN_FIELDS):
            var = tk.BooleanVar(
                value=settings.get(key, "0") in {"1", "true", "True"}
            )
            ttk.Checkbutton(
                self,
                text=label,
                variable=var,
            ).grid(
                row=index,
                column=0,
                columnspan=2,
                sticky="w",
                padx=10,
                pady=4,
            )
            self.boolean_vars[key] = var

        row = len(self.BOOLEAN_FIELDS)
        ttk.Label(self, text="Kurs uznany za stary po godzinach").grid(
            row=row,
            column=0,
            sticky="w",
            padx=10,
            pady=5,
        )
        self.quote_hours = ttk.Entry(self, width=12)
        self.quote_hours.grid(row=row, column=1, padx=10, pady=5)
        self.quote_hours.insert(0, settings.get("quote_stale_hours", "36"))

        ttk.Label(self, text="Fundamenty uznane za stare po dniach").grid(
            row=row + 1,
            column=0,
            sticky="w",
            padx=10,
            pady=5,
        )
        self.fund_days = ttk.Entry(self, width=12)
        self.fund_days.grid(row=row + 1, column=1, padx=10, pady=5)
        self.fund_days.insert(0, settings.get("fundamentals_stale_days", "30"))

        buttons = ttk.Frame(self)
        buttons.grid(row=row + 2, column=0, columnspan=2, pady=12)
        ttk.Button(buttons, text="Zapisz", command=self.save).pack(
            side="left", padx=4
        )
        ttk.Button(buttons, text="Anuluj", command=self.destroy).pack(
            side="left", padx=4
        )

        self.transient(parent)
        self.grab_set()

    def save(self):
        try:
            quote_hours = float(self.quote_hours.get().replace(",", "."))
            fund_days = float(self.fund_days.get().replace(",", "."))
        except ValueError:
            messagebox.showerror(
                "Automatyzacja",
                "Progi czasu muszą być liczbami.",
                parent=self,
            )
            return

        for key, var in self.boolean_vars.items():
            set_setting(self.connection, key, "1" if var.get() else "0")
        set_setting(self.connection, "quote_stale_hours", str(quote_hours))
        set_setting(self.connection, "fundamentals_stale_days", str(fund_days))
        self.result = True
        self.destroy()


class AutomationTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self.running = False
        self._build()
        self.refresh_all()

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        self.full_button = ttk.Button(
            toolbar,
            text="Wykonaj pełną aktualizację",
            command=self.start_full_update,
        )
        self.full_button.pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Sprawdź jakość danych",
            command=self.run_quality_only,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Ustawienia",
            command=self.open_settings,
        ).pack(side="left", padx=12)

        ttk.Button(
            toolbar,
            text="Odśwież widok",
            command=self.refresh_all,
        ).pack(side="left", padx=3)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(toolbar, textvariable=self.status_var).pack(
            side="left", padx=15
        )

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("last", "Ostatnie uruchomienie"),
            ("status", "Status"),
            ("duration", "Czas"),
            ("issues", "Otwarte problemy"),
            ("high", "Problemy wysokie"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, font=("Sans", 12, "bold")).pack()
            self.metrics[key] = var

        self.progress = ttk.Progressbar(
            self,
            mode="determinate",
            maximum=9,
        )
        self.progress.pack(fill="x", pady=(0, 8))

        self.task_status = tk.StringVar(value="")
        ttk.Label(self, textvariable=self.task_status).pack(
            anchor="w", pady=(0, 8)
        )

        panes = ttk.Panedwindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)

        top = ttk.Panedwindow(panes, orient="horizontal")
        panes.add(top, weight=3)

        left = ttk.Frame(top)
        top.add(left, weight=2)
        ttk.Label(left, text="Historia pełnych aktualizacji", font=("Sans", 11, "bold")).pack(anchor="w")
        self.runs_tree = ttk.Treeview(
            left,
            columns=("id", "start", "status", "duration", "summary"),
            show="headings",
            height=12,
        )
        for column, heading, width in [
            ("id", "ID", 55),
            ("start", "Start", 145),
            ("status", "Status", 90),
            ("duration", "Czas s", 80),
            ("summary", "Podsumowanie", 420),
        ]:
            self.runs_tree.heading(column, text=heading)
            self.runs_tree.column(column, width=width, anchor="center")
        self.runs_tree.pack(fill="both", expand=True, pady=4)
        self.runs_tree.bind("<<TreeviewSelect>>", self.show_tasks)

        right = ttk.Frame(top)
        top.add(right, weight=3)
        ttk.Label(right, text="Etapy wybranego uruchomienia", font=("Sans", 11, "bold")).pack(anchor="w")
        self.tasks_tree = ttk.Treeview(
            right,
            columns=("task", "status", "count", "duration", "message"),
            show="headings",
            height=12,
        )
        for column, heading, width in [
            ("task", "Etap", 130),
            ("status", "Status", 90),
            ("count", "Liczba", 70),
            ("duration", "Czas s", 75),
            ("message", "Wynik / błąd", 500),
        ]:
            self.tasks_tree.heading(column, text=heading)
            self.tasks_tree.column(column, width=width, anchor="center")
        self.tasks_tree.pack(fill="both", expand=True, pady=4)

        bottom = ttk.Frame(panes)
        panes.add(bottom, weight=2)
        bar = ttk.Frame(bottom)
        bar.pack(fill="x")
        ttk.Label(bar, text="Kontrola jakości danych", font=("Sans", 11, "bold")).pack(side="left")
        self.issue_status = tk.StringVar(value="OPEN")
        ttk.Combobox(
            bar,
            textvariable=self.issue_status,
            state="readonly",
            values=["OPEN", "RESOLVED", "ALL"],
            width=12,
        ).pack(side="right")
        ttk.Button(
            bar,
            text="Zastosuj",
            command=self.refresh_issues,
        ).pack(side="right", padx=4)

        self.issues_tree = ttk.Treeview(
            bottom,
            columns=("severity", "category", "ticker", "description", "status", "date"),
            show="headings",
            height=10,
        )
        for column, heading, width in [
            ("severity", "Waga", 80),
            ("category", "Kategoria", 100),
            ("ticker", "Ticker", 75),
            ("description", "Opis", 620),
            ("status", "Status", 90),
            ("date", "Wykryto", 145),
        ]:
            self.issues_tree.heading(column, text=heading)
            self.issues_tree.column(column, width=width, anchor="center")
        self.issues_tree.tag_configure("HIGH", background="#f4cccc")
        self.issues_tree.tag_configure("MEDIUM", background="#fff2cc")
        self.issues_tree.tag_configure("LOW", background="#d9ead3")
        self.issues_tree.pack(fill="both", expand=True, pady=4)

    def start_full_update(self):
        if self.running:
            return
        self.running = True
        self.full_button.configure(state="disabled")
        self.progress["value"] = 0
        self.status_var.set("Pełna aktualizacja w toku…")
        threading.Thread(target=self._worker, daemon=True).start()

    def _progress_callback(self, task, status):
        def update():
            self.task_status.set(f"{task}: {status}")
            if status in {"SUKCES", "BŁĄD", "POMINIĘTO"}:
                self.progress["value"] = min(
                    9,
                    float(self.progress["value"]) + 1,
                )
        self.after(0, update)

    def _worker(self):
        connection = connect()
        init_schema(connection)
        try:
            result = run_full_update(
                connection,
                progress_callback=self._progress_callback,
            )
            connection.close()
            self.after(0, lambda: self._success(result))
        except Exception as exc:
            log_exception("Pełna automatyzacja", exc)
            connection.close()
            error_text = str(exc)
            self.after(0, lambda: self._error(error_text))

    def _success(self, result):
        self.running = False
        self.full_button.configure(state="normal")
        self.status_var.set(
            f"Zakończono: {result['status']} w {result['duration']:.1f} s"
        )
        self.refresh_all()
        if result["failures"]:
            messagebox.showwarning(
                "Automatyzacja",
                "Aktualizacja zakończona z błędami:\n\n"
                + "\n".join(result["failures"]),
            )
        else:
            messagebox.showinfo(
                "Automatyzacja",
                "Pełna aktualizacja zakończona poprawnie.",
            )

    def _error(self, error):
        self.running = False
        self.full_button.configure(state="normal")
        self.status_var.set("Błąd automatyzacji")
        messagebox.showerror(
            "Automatyzacja",
            f"{error}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
        )

    def run_quality_only(self):
        self.ensure_connection()
        settings = get_settings(self.connection)
        try:
            result = run_quality_checks(
                self.connection,
                quote_stale_hours=float(settings.get("quote_stale_hours", "36")),
                fundamentals_stale_days=float(
                    settings.get("fundamentals_stale_days", "30")
                ),
            )
            self.refresh_all()
            messagebox.showinfo(
                "Kontrola danych",
                f"Otwarte problemy: {result['open']}\n"
                f"Wysokie: {result['high']}\n"
                f"Średnie: {result['medium']}\n"
                f"Niskie: {result['low']}\n"
                f"Rozwiązane: {result['resolved']}",
            )
        except Exception as exc:
            log_exception("Kontrola jakości danych", exc)
            messagebox.showerror("Kontrola danych", str(exc))

    def open_settings(self):
        dialog = AutomationSettingsDialog(self, self.connection)
        self.wait_window(dialog)
        if dialog.result:
            self.status_var.set("Ustawienia zapisane")

    def refresh_all(self):
        self.ensure_connection()
        self.refresh_runs()
        self.refresh_issues()

    def refresh_runs(self):
        self.runs_tree.delete(*self.runs_tree.get_children())
        rows = recent_runs(self.connection)
        for row in rows:
            self.runs_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["id"],
                    row["started_at"],
                    row["status"],
                    f"{row['duration_seconds']:.1f}",
                    row["summary"],
                ),
            )

        if rows:
            latest = rows[0]
            self.metrics["last"].set(latest["started_at"])
            self.metrics["status"].set(latest["status"])
            self.metrics["duration"].set(
                f"{latest['duration_seconds']:.1f} s"
            )
        else:
            self.metrics["last"].set("—")
            self.metrics["status"].set("—")
            self.metrics["duration"].set("—")

    def show_tasks(self, event=None):
        selected = self.runs_tree.selection()
        if not selected:
            return
        run_id = int(selected[0])
        self.tasks_tree.delete(*self.tasks_tree.get_children())
        for row in run_tasks(self.connection, run_id):
            message = row["error"] or row["message"]
            if len(message) > 500:
                message = message[:500] + "…"
            self.tasks_tree.insert(
                "",
                "end",
                values=(
                    row["task_name"],
                    row["status"],
                    row["processed_count"],
                    f"{row['duration_seconds']:.1f}",
                    message,
                ),
            )

    def refresh_issues(self):
        self.ensure_connection()
        rows = quality_issues(
            self.connection,
            status=self.issue_status.get(),
        )
        self.issues_tree.delete(*self.issues_tree.get_children())
        for row in rows:
            self.issues_tree.insert(
                "",
                "end",
                tags=(row["severity"],),
                values=(
                    row["severity"],
                    row["category"],
                    row["ticker"],
                    row["description"],
                    row["status"],
                    row["detected_at"],
                ),
            )

        open_rows = quality_issues(self.connection, status="OPEN")
        high = sum(1 for row in open_rows if row["severity"] == "HIGH")
        self.metrics["issues"].set(str(len(open_rows)))
        self.metrics["high"].set(str(high))
