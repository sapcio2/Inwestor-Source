from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from app.database.db import connect, init_schema
from app.decision.strategy_effectiveness import (
    create_manual_error,
    list_manual_errors,
    report_history,
    save_strategy_report,
    strategy_report,
    update_error_status,
)
from app.services.logging_service import LOG_PATH, log_exception


class StrategyEffectivenessTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.report = None
        self._build()
        self.refresh()

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def _build(self):
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            header,
            text="Skuteczność strategii i błędy inwestora 3.6",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz raport",
            command=self.save_report,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Przelicz",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("count", "Decyzje"),
            ("average", "Średni wynik"),
            ("success", "Skuteczność"),
            ("seven", "Po 7 dniach"),
            ("thirty", "Po 30 dniach"),
            ("ninety", "Po 90 dniach"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=3)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=var,
                style="Metric.TLabel",
                wraplength=160,
                justify="center",
            ).pack()
            self.metrics[key] = var

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.summary_page = ttk.Frame(self.notebook, padding=8)
        self.scores_page = ttk.Frame(self.notebook, padding=8)
        self.signals_page = ttk.Frame(self.notebook, padding=8)
        self.errors_page = ttk.Frame(self.notebook, padding=8)
        self.decisions_page = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.summary_page, text="Co działa")
        self.notebook.add(self.scores_page, text="Ocena silnika")
        self.notebook.add(self.signals_page, text="Sygnały i działania")
        self.notebook.add(self.errors_page, text="Błędy inwestora")
        self.notebook.add(self.decisions_page, text="Najlepsze i najgorsze")

        self._build_summary()
        self._build_scores()
        self._build_signals()
        self._build_errors()
        self._build_decisions()

    def _build_summary(self):
        self.summary_text = tk.Text(
            self.summary_page,
            wrap="word",
            height=15,
        )
        self.summary_text.pack(fill="both", expand=True)

        history_frame = ttk.LabelFrame(
            self.summary_page,
            text="Historia raportów",
            padding=7,
        )
        history_frame.pack(fill="x", pady=(8, 0))
        self.history_tree = ttk.Treeview(
            history_frame,
            columns=("date", "count", "average", "success"),
            show="headings",
            height=6,
        )
        for col, heading, width in [
            ("date", "Data", 150),
            ("count", "Decyzje", 80),
            ("average", "Śr. wynik %", 110),
            ("success", "Skuteczność %", 110),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="x")

    def _build_scores(self):
        self.scores_tree = ttk.Treeview(
            self.scores_page,
            columns=("bucket", "count", "average", "median", "success"),
            show="headings",
        )
        for col, heading, width in [
            ("bucket", "Ocena silnika", 140),
            ("count", "Liczba", 80),
            ("average", "Średni wynik %", 130),
            ("median", "Mediana %", 110),
            ("success", "Skuteczność %", 120),
        ]:
            self.scores_tree.heading(col, text=heading)
            self.scores_tree.column(col, width=width, anchor="center")
        self.scores_tree.pack(fill="both", expand=True)

    def _build_signals(self):
        panes = ttk.Panedwindow(self.signals_page, orient="horizontal")
        panes.pack(fill="both", expand=True)

        signal_frame = ttk.LabelFrame(panes, text="Sygnały", padding=7)
        action_frame = ttk.LabelFrame(panes, text="Rodzaje decyzji", padding=7)
        panes.add(signal_frame, weight=1)
        panes.add(action_frame, weight=1)

        self.signal_tree = self._stats_tree(signal_frame, "Sygnał")
        self.action_tree = self._stats_tree(action_frame, "Działanie")

    @staticmethod
    def _stats_tree(parent, first_heading):
        tree = ttk.Treeview(
            parent,
            columns=("group", "count", "average", "success"),
            show="headings",
        )
        for col, heading, width in [
            ("group", first_heading, 170),
            ("count", "Liczba", 75),
            ("average", "Śr. wynik %", 110),
            ("success", "Skuteczność %", 115),
        ]:
            tree.heading(col, text=heading)
            tree.column(col, width=width, anchor="center")
        tree.pack(fill="both", expand=True)
        return tree

    def _build_errors(self):
        toolbar = ttk.Frame(self.errors_page)
        toolbar.pack(fill="x", pady=(0, 6))
        ttk.Button(
            toolbar,
            text="Dodaj własny błąd",
            command=self.add_manual_error,
        ).pack(side="left", padx=3)
        ttk.Button(
            toolbar,
            text="Oznacz jako rozwiązany",
            command=lambda: self.change_error_status("ROZWIĄZANY"),
        ).pack(side="left", padx=3)
        ttk.Button(
            toolbar,
            text="Ignoruj",
            command=lambda: self.change_error_status("IGNOROWANY"),
        ).pack(side="left", padx=3)

        panes = ttk.Panedwindow(self.errors_page, orient="vertical")
        panes.pack(fill="both", expand=True)

        detected_frame = ttk.LabelFrame(
            panes,
            text="Błędy wykryte automatycznie",
            padding=7,
        )
        panes.add(detected_frame, weight=2)

        self.detected_errors_tree = ttk.Treeview(
            detected_frame,
            columns=("error", "count", "average", "success"),
            show="headings",
        )
        for col, heading, width in [
            ("error", "Błąd", 360),
            ("count", "Liczba", 80),
            ("average", "Śr. wynik %", 110),
            ("success", "Skuteczność %", 120),
        ]:
            self.detected_errors_tree.heading(col, text=heading)
            self.detected_errors_tree.column(col, width=width, anchor="center")
        self.detected_errors_tree.pack(fill="both", expand=True)

        manual_frame = ttk.LabelFrame(
            panes,
            text="Dziennik błędów i reguł naprawczych",
            padding=7,
        )
        panes.add(manual_frame, weight=2)

        self.manual_errors_tree = ttk.Treeview(
            manual_frame,
            columns=(
                "date", "ticker", "type", "severity",
                "description", "rule", "status"
            ),
            show="headings",
        )
        for col, heading, width in [
            ("date", "Data", 140),
            ("ticker", "Ticker", 75),
            ("type", "Typ błędu", 180),
            ("severity", "Waga", 65),
            ("description", "Opis", 260),
            ("rule", "Reguła naprawcza", 300),
            ("status", "Status", 95),
        ]:
            self.manual_errors_tree.heading(col, text=heading)
            self.manual_errors_tree.column(col, width=width, anchor="center")
        self.manual_errors_tree.pack(fill="both", expand=True)

    def _build_decisions(self):
        panes = ttk.Panedwindow(self.decisions_page, orient="horizontal")
        panes.pack(fill="both", expand=True)

        best_frame = ttk.LabelFrame(panes, text="Najlepsze decyzje", padding=7)
        worst_frame = ttk.LabelFrame(panes, text="Najgorsze decyzje", padding=7)
        panes.add(best_frame, weight=1)
        panes.add(worst_frame, weight=1)

        self.best_tree = self._decision_tree(best_frame)
        self.worst_tree = self._decision_tree(worst_frame)

    @staticmethod
    def _decision_tree(parent):
        tree = ttk.Treeview(
            parent,
            columns=("ticker", "action", "age", "score", "confidence", "result"),
            show="headings",
        )
        for col, heading, width in [
            ("ticker", "Ticker", 75),
            ("action", "Działanie", 100),
            ("age", "Dni", 65),
            ("score", "Ocena", 70),
            ("confidence", "Pewność", 80),
            ("result", "Wynik %", 90),
        ]:
            tree.heading(col, text=heading)
            tree.column(col, width=width, anchor="center")
        tree.pack(fill="both", expand=True)
        return tree

    @staticmethod
    def fmt(value):
        return f"{value:+.2f}%"

    def refresh(self):
        self.ensure_connection()
        try:
            self.report = strategy_report(self.connection)
        except Exception as exc:
            log_exception("Skuteczność strategii 3.6", exc)
            messagebox.showerror(
                "Skuteczność strategii",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        report = self.report
        self.metrics["count"].set(str(report["decision_count"]))
        self.metrics["average"].set(self.fmt(report["current"]["average"]))
        self.metrics["success"].set(
            f"{report['current']['success_rate']:.1f}%"
        )
        for key, days in (("seven", "7"), ("thirty", "30"), ("ninety", "90")):
            item = report["horizons"][days]
            self.metrics[key].set(
                "brak danych"
                if item["count"] == 0
                else f"{item['average']:+.2f}% / {item['success_rate']:.0f}%"
            )

        lines = [
            "RAPORT: CO DZIAŁA W TWOJEJ STRATEGII",
            "",
        ]
        lines.extend(f"• {item}" for item in report["insights"])
        lines.extend([
            "",
            "INTERPRETACJA:",
            "• średni wynik pokazuje skalę rezultatu,",
            "• skuteczność pokazuje odsetek decyzji z dodatnim wynikiem,",
            "• wynik bieżący jest liczony do aktualnego kursu,",
            "• 7/30/90 dni wymaga zapisanej historii cen.",
            "",
            "Raport jest statystycznym narzędziem pomocniczym, "
            "a nie rekomendacją inwestycyjną.",
        ])
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", "\n".join(lines))

        self._fill_stats(self.scores_tree, report["score_buckets"])
        self._fill_stats(self.signal_tree, report["signal_stats"])
        self._fill_stats(self.action_tree, report["action_stats"])
        self._fill_errors(report["errors"])
        self._fill_decisions(self.best_tree, report["best"])
        self._fill_decisions(self.worst_tree, report["worst"])
        self.refresh_history()
        self.refresh_manual_errors()

    def _fill_stats(self, tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert(
                "",
                "end",
                values=(
                    row["group"],
                    row["count"],
                    f"{row['average']:+.2f}",
                    f"{row.get('median', 0):+.2f}",
                    f"{row['success_rate']:.1f}",
                ) if tree is self.scores_tree else (
                    row["group"],
                    row["count"],
                    f"{row['average']:+.2f}",
                    f"{row['success_rate']:.1f}",
                ),
            )

    def _fill_errors(self, rows):
        self.detected_errors_tree.delete(
            *self.detected_errors_tree.get_children()
        )
        for row in rows:
            self.detected_errors_tree.insert(
                "",
                "end",
                values=(
                    row["error"],
                    row["count"],
                    f"{row['average']:+.2f}",
                    f"{row['success_rate']:.1f}",
                ),
            )

    @staticmethod
    def _fill_decisions(tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["action"],
                    row["age_days"],
                    row["engine_score"],
                    f"{row['confidence']}%",
                    f"{row['result_pct']:+.2f}",
                ),
            )

    def save_report(self):
        if not self.report:
            return
        try:
            report_id = save_strategy_report(self.connection, self.report)
            self.refresh_history()
            messagebox.showinfo(
                "Skuteczność strategii",
                f"Zapisano raport nr {report_id}.",
            )
        except Exception as exc:
            messagebox.showerror("Skuteczność strategii", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in report_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    row["decision_count"],
                    f"{row['average_return']:+.2f}",
                    f"{row['success_rate']:.1f}",
                ),
            )

    def add_manual_error(self):
        ticker = simpledialog.askstring(
            "Błąd inwestora",
            "Ticker:",
            parent=self,
        )
        if ticker is None:
            return
        error_type = simpledialog.askstring(
            "Błąd inwestora",
            "Typ błędu:",
            parent=self,
        )
        if not error_type:
            return
        severity_text = simpledialog.askstring(
            "Błąd inwestora",
            "Waga 1–5:",
            parent=self,
        )
        description = simpledialog.askstring(
            "Błąd inwestora",
            "Opis:",
            parent=self,
        ) or ""
        rule = simpledialog.askstring(
            "Błąd inwestora",
            "Reguła naprawcza:",
            parent=self,
        ) or ""
        try:
            severity = int(severity_text or "3")
            severity = max(1, min(5, severity))
            create_manual_error(
                self.connection,
                decision_id=None,
                ticker=ticker.upper().strip(),
                error_type=error_type.strip(),
                severity=severity,
                description=description.strip(),
                corrective_rule=rule.strip(),
            )
            self.refresh_manual_errors()
        except Exception as exc:
            messagebox.showerror("Błąd inwestora", str(exc))

    def refresh_manual_errors(self):
        self.manual_errors_tree.delete(
            *self.manual_errors_tree.get_children()
        )
        for row in list_manual_errors(self.connection):
            self.manual_errors_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["created_at"],
                    row["ticker"],
                    row["error_type"],
                    row["severity"],
                    row["description"],
                    row["corrective_rule"],
                    row["status"],
                ),
            )

    def change_error_status(self, status):
        selected = self.manual_errors_tree.selection()
        if not selected:
            messagebox.showinfo(
                "Błędy inwestora",
                "Najpierw wybierz wpis.",
            )
            return
        try:
            update_error_status(
                self.connection,
                int(selected[0]),
                status,
            )
            self.refresh_manual_errors()
        except Exception as exc:
            messagebox.showerror("Błędy inwestora", str(exc))
