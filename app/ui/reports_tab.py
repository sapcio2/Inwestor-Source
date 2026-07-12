from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from app.config import REPORTS_DIR
from app.database.db import connect, init_schema
from app.services.daily_reports import (
    build_daily_report,
    create_report_files,
    render_text,
    save_report_snapshot,
)
from app.services.logging_service import LOG_PATH, log_exception


class ReportsTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self.current_report = None
        self.last_files = {}
        self._build()
        self.refresh_history()

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Button(
            toolbar,
            text="Generuj raport",
            command=self.generate,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Zapisz HTML + TXT + CSV",
            command=self.save_files,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Otwórz ostatni HTML",
            command=self.open_last_html,
        ).pack(side="left", padx=3)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(toolbar, textvariable=self.status_var).pack(
            side="left", padx=15
        )

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("value", "Wartość portfela"),
            ("gain", "Wynik"),
            ("risk", "Ryzyko"),
            ("alerts", "Aktywne alerty"),
            ("events", "Wydarzenia 30 dni"),
            ("positions", "Pozycje"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, font=("Sans", 12, "bold")).pack()
            self.metrics[key] = var

        panes = ttk.Panedwindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True)

        left = ttk.Frame(panes)
        panes.add(left, weight=3)
        ttk.Label(left, text="Podgląd raportu", font=("Sans", 11, "bold")).pack(anchor="w")
        self.preview = tk.Text(left, wrap="word")
        self.preview.pack(fill="both", expand=True, pady=(4, 0))

        right = ttk.Frame(panes)
        panes.add(right, weight=2)

        ttk.Label(right, text="Plan działań", font=("Sans", 11, "bold")).pack(anchor="w")
        self.actions = tk.Text(right, wrap="word", height=10)
        self.actions.pack(fill="x", pady=(4, 10))

        ttk.Label(right, text="Historia raportów", font=("Sans", 11, "bold")).pack(anchor="w")
        self.history_tree = ttk.Treeview(
            right,
            columns=("date", "value", "gain", "risk", "alerts", "events"),
            show="headings",
            height=18,
        )
        for column, heading, width in [
            ("date", "Data", 145),
            ("value", "Wartość", 105),
            ("gain", "Wynik", 100),
            ("risk", "Ryzyko", 65),
            ("alerts", "Alerty", 60),
            ("events", "Wydarzenia", 75),
        ]:
            self.history_tree.heading(column, text=heading)
            self.history_tree.column(column, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True, pady=(4, 0))

    def generate(self):
        self.ensure_connection()
        try:
            report = build_daily_report(self.connection)
        except Exception as exc:
            log_exception("Generowanie raportu dziennego", exc)
            messagebox.showerror(
                "Raporty",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.current_report = report
        self.show_report(report)
        self.status_var.set(f"Raport wygenerowany: {report['generated_at']}")

    def show_report(self, report):
        self.metrics["value"].set(
            f"{report['portfolio']['total_value']:,.2f} zł"
        )
        self.metrics["gain"].set(
            f"{report['portfolio']['total_gain']:+,.2f} zł"
        )
        self.metrics["risk"].set(f"{report['risk']['score']}/100")
        self.metrics["alerts"].set(str(len(report["alerts"])))
        self.metrics["events"].set(str(len(report["upcoming_events"])))
        self.metrics["positions"].set(
            str(report["portfolio"]["position_count"])
        )

        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", render_text(report))

        self.actions.delete("1.0", "end")
        for item in report["recommendations"]:
            self.actions.insert("end", f"• {item}\n")

    def save_files(self):
        if not self.current_report:
            self.generate()
        if not self.current_report:
            return

        try:
            folder = REPORTS_DIR / self.current_report["report_date"]
            files = create_report_files(self.current_report, folder)
            report_id = save_report_snapshot(
                self.connection,
                self.current_report,
                html_path=str(files["html"]),
                text_path=str(files["text"]),
            )
            self.last_files = files
            self.refresh_history()
            messagebox.showinfo(
                "Raporty",
                f"Zapisano raport nr {report_id}:\n\n"
                f"HTML: {files['html']}\n"
                f"TXT: {files['text']}\n"
                f"CSV: {files['csv']}",
            )
        except Exception as exc:
            log_exception("Zapisywanie raportu dziennego", exc)
            messagebox.showerror("Raporty", str(exc))

    def open_last_html(self):
        path = self.last_files.get("html")
        if not path:
            messagebox.showinfo(
                "Raporty",
                "Najpierw zapisz raport do plików.",
            )
            return
        try:
            os.system(f'xdg-open "{path}" >/dev/null 2>&1 &')
        except Exception as exc:
            messagebox.showerror("Raporty", str(exc))

    def refresh_history(self):
        self.ensure_connection()
        self.history_tree.delete(*self.history_tree.get_children())
        rows = self.connection.execute(
            """
            SELECT id,created_at,total_value_pln,total_gain_pln,
                   risk_score,active_alerts,upcoming_events
            FROM generated_reports
            ORDER BY created_at DESC
            LIMIT 200
            """
        ).fetchall()
        for row in rows:
            self.history_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["created_at"],
                    f"{row['total_value_pln']:,.2f}",
                    f"{row['total_gain_pln']:+,.2f}",
                    row["risk_score"],
                    row["active_alerts"],
                    row["upcoming_events"],
                ),
            )
