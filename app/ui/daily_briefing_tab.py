from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.decision.daily_briefing import (
    briefing_history,
    build_daily_briefing,
    save_daily_briefing,
)
from app.services.logging_service import LOG_PATH, log_exception


class DailyBriefingTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.briefing = None
        self.rows = []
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
            text="Automatyczny Doradca — Daily Briefing 3.10",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Label(header, text="Gotówka PLN").pack(side="left", padx=(20, 4))
        self.cash_var = tk.StringVar(value="40000")
        ttk.Entry(
            header,
            textvariable=self.cash_var,
            width=13,
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz briefing",
            command=self.save,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Generuj briefing",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("decision", "Decyzja dnia"),
            ("score", "Ocena portfela"),
            ("market", "Rynek"),
            ("cash", "Gotówka"),
            ("planned", "Planowane zakupy"),
            ("events", "Pilne wydarzenia"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=3)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=var,
                style="Metric.TLabel",
                wraplength=170,
                justify="center",
            ).pack()
            self.metrics[key] = var

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.today_page = ttk.Frame(self.notebook, padding=8)
        self.tomorrow_page = ttk.Frame(self.notebook, padding=8)
        self.week_page = ttk.Frame(self.notebook, padding=8)
        self.alerts_page = ttk.Frame(self.notebook, padding=8)
        self.history_page = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.today_page, text="Plan na dziś")
        self.notebook.add(self.tomorrow_page, text="Plan warunkowy")
        self.notebook.add(self.week_page, text="Tydzień")
        self.notebook.add(self.alerts_page, text="Alerty")
        self.notebook.add(self.history_page, text="Historia")

        self._build_today()
        self._build_tomorrow()
        self._build_week()
        self._build_alerts()
        self._build_history()

    def _build_today(self):
        panes = ttk.Panedwindow(self.today_page, orient="vertical")
        panes.pack(fill="both", expand=True)

        report_frame = ttk.LabelFrame(
            panes,
            text="Podsumowanie dnia",
            padding=7,
        )
        panes.add(report_frame, weight=2)

        self.report_text = tk.Text(report_frame, wrap="word", height=12)
        report_scroll = ttk.Scrollbar(
            report_frame,
            orient="vertical",
            command=self.report_text.yview,
        )
        self.report_text.configure(yscrollcommand=report_scroll.set)
        self.report_text.grid(row=0, column=0, sticky="nsew")
        report_scroll.grid(row=0, column=1, sticky="ns")
        report_frame.rowconfigure(0, weight=1)
        report_frame.columnconfigure(0, weight=1)

        table_frame = ttk.LabelFrame(
            panes,
            text="Priorytety",
            padding=7,
        )
        panes.add(table_frame, weight=3)

        columns = (
            "priority", "ticker", "action", "score", "confidence",
            "weight", "amount", "shares", "event", "signal"
        )
        headings = (
            "#", "Ticker", "Działanie", "Ocena", "Pewność",
            "Waga %", "Kwota PLN", "Akcje", "Wydarzenie", "Sygnał"
        )
        widths = (45, 70, 210, 65, 75, 70, 110, 70, 190, 120)

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for col, heading, width in zip(columns, headings, widths):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        self.tree.tag_configure("buy", background="#cfe8cf")
        self.tree.tag_configure("wait", background="#fff2cc")
        self.tree.tag_configure("risk", background="#f4cccc")
        self.tree.tag_configure("data", background="#eeeeee")

        ybar = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview,
        )
        xbar = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview,
        )
        self.tree.configure(
            yscrollcommand=ybar.set,
            xscrollcommand=xbar.set,
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def _build_tomorrow(self):
        self.conditions_tree = ttk.Treeview(
            self.tomorrow_page,
            columns=("ticker", "condition", "action"),
            show="headings",
        )
        self.conditions_tree.heading("ticker", text="Ticker")
        self.conditions_tree.heading("condition", text="Jeżeli...")
        self.conditions_tree.heading("action", text="Wtedy...")
        self.conditions_tree.column("ticker", width=90, anchor="center")
        self.conditions_tree.column("condition", width=420, anchor="w")
        self.conditions_tree.column("action", width=520, anchor="w")
        self.conditions_tree.pack(fill="both", expand=True)

    def _build_week(self):
        self.week_text = tk.Text(
            self.week_page,
            wrap="word",
            height=14,
        )
        self.week_text.pack(fill="both", expand=True)

    def _build_alerts(self):
        self.alerts_tree = ttk.Treeview(
            self.alerts_page,
            columns=("severity", "ticker", "message"),
            show="headings",
        )
        self.alerts_tree.heading("severity", text="Ważność")
        self.alerts_tree.heading("ticker", text="Ticker")
        self.alerts_tree.heading("message", text="Komunikat")
        self.alerts_tree.column("severity", width=100, anchor="center")
        self.alerts_tree.column("ticker", width=90, anchor="center")
        self.alerts_tree.column("message", width=760, anchor="w")
        self.alerts_tree.tag_configure("high", background="#f4cccc")
        self.alerts_tree.tag_configure("medium", background="#fff2cc")
        self.alerts_tree.pack(fill="both", expand=True)

    def _build_history(self):
        self.history_tree = ttk.Treeview(
            self.history_page,
            columns=(
                "date", "decision", "value", "score", "confidence",
                "cash", "reserve", "planned", "market"
            ),
            show="headings",
        )
        for col, heading, width in [
            ("date", "Data", 150),
            ("decision", "Decyzja dnia", 250),
            ("value", "Portfel", 120),
            ("score", "Ocena", 70),
            ("confidence", "Pewność", 80),
            ("cash", "Gotówka", 110),
            ("reserve", "Rezerwa", 110),
            ("planned", "Planowane", 110),
            ("market", "Rynek", 70),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True)

    @staticmethod
    def number(value: str) -> float:
        try:
            return float(value.replace(",", "."))
        except ValueError as exc:
            raise ValueError("Gotówka musi być liczbą.") from exc

    def refresh(self):
        self.ensure_connection()
        try:
            cash = self.number(self.cash_var.get())
            self.briefing = build_daily_briefing(
                self.connection,
                cash,
            )
        except Exception as exc:
            log_exception("Daily Briefing 3.10", exc)
            messagebox.showerror(
                "Daily Briefing",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        b = self.briefing
        self.metrics["decision"].set(b["day_decision"])
        self.metrics["score"].set(
            f"{b['portfolio_score']}/100 ({b['confidence']}%)"
        )
        self.metrics["market"].set(
            f"{b['market']['label']} {b['market']['score']}/100"
        )
        self.metrics["cash"].set(f"{b['available_cash']:,.2f} zł")
        self.metrics["planned"].set(f"{b['planned']:,.2f} zł")
        self.metrics["events"].set(str(len(b["urgent_events"])))

        lines = [
            "PLAN NA DZISIAJ",
            "",
            f"Decyzja dnia: {b['day_decision']}",
            f"Portfel: {b['portfolio_value']:,.2f} zł",
            f"Wynik: {b['portfolio_gain']:+,.2f} zł",
            f"Ocena: {b['portfolio_score']}/100",
            f"Pewność danych: {b['confidence']}%",
            f"Rynek: {b['market']['label']} ({b['market']['score']}/100)",
            f"Gotówka: {b['available_cash']:,.2f} zł",
            f"Rezerwa: {b['reserve']:,.2f} zł",
            f"Planowane zakupy: {b['planned']:,.2f} zł",
            "",
            "NAJWAŻNIEJSZE DZIAŁANIA:",
        ]

        if b["top_actions"]:
            for row in b["top_actions"]:
                text = (
                    f"• {row['ticker']}: {row['action']} "
                    f"(ocena {row['score']}, pewność {row['confidence']}%)"
                )
                if row["recommended_amount_pln"] > 0:
                    text += (
                        f" — {row['recommended_shares']} szt., "
                        f"ok. {row['recommended_amount_pln']:,.2f} zł"
                    )
                lines.append(text)
        else:
            lines.append("• Brak pilnych działań.")

        if b["today_events"]:
            lines.extend(["", "WYDARZENIA DZISIAJ:"])
            for event in b["today_events"]:
                lines.append(
                    f"• {event['ticker']}: {event['event_type']}"
                )

        lines.extend([
            "",
            "To automatyczny raport pomocniczy. "
            "Nie składa zleceń i nie stanowi rekomendacji inwestycyjnej.",
        ])
        self.report_text.delete("1.0", "end")
        self.report_text.insert("1.0", "\n".join(lines))

        self.rows = b["priorities"]
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self.rows):
            if row["action"] == "KUP W TRANSZACH":
                tag = "buy"
            elif row["action"] in {
                "OGRANICZ RYZYKO",
                "ROZWAŻ REDUKCJĘ",
                "NIE ZWIĘKSZAJ",
            }:
                tag = "risk"
            elif row["action"] == "UZUPEŁNIJ DANE":
                tag = "data"
            else:
                tag = "wait"

            event_text = ""
            if row["event_days"] is not None:
                event_text = (
                    f"{row['event_type']} za {row['event_days']} dni"
                )

            self.tree.insert(
                "",
                "end",
                iid=str(index),
                tags=(tag,),
                values=(
                    row["priority"],
                    row["ticker"],
                    row["action"],
                    row["score"],
                    f"{row['confidence']}%",
                    f"{row['current_weight_pct']:.2f}",
                    f"{row['recommended_amount_pln']:,.2f}",
                    row["recommended_shares"],
                    event_text,
                    row["signal"],
                ),
            )

        self.conditions_tree.delete(*self.conditions_tree.get_children())
        for row in b["conditional_plan"]:
            self.conditions_tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["condition"],
                    row["action"],
                ),
            )

        weekly = b["weekly"]
        week_lines = ["PODSUMOWANIE TYGODNIA", ""]
        if weekly["portfolio_return_pct"] is None:
            week_lines.append(
                "Za mało zapisanych migawek portfela, aby policzyć tydzień."
            )
        else:
            week_lines.append(
                f"Portfel: {weekly['portfolio_return_pct']:+.2f}%"
            )
            if weekly["benchmark_return_pct"] is not None:
                week_lines.append(
                    f"{weekly['benchmark_name']}: "
                    f"{weekly['benchmark_return_pct']:+.2f}%"
                )
                week_lines.append(
                    f"Różnica: {weekly['difference_pp']:+.2f} pp."
                )
                week_lines.append(
                    "Portfel pokonał benchmark."
                    if weekly["difference_pp"] > 0
                    else "Benchmark był lepszy od portfela."
                )

        week_lines.extend(["", "TEMPERATURA RYNKU:"])
        week_lines.extend(
            f"• {reason}" for reason in b["market"]["reasons"]
        )
        self.week_text.delete("1.0", "end")
        self.week_text.insert("1.0", "\n".join(week_lines))

        self.alerts_tree.delete(*self.alerts_tree.get_children())
        for alert in b["alerts"]:
            tag = "high" if alert["severity"] == "WYSOKI" else "medium"
            self.alerts_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    alert["severity"],
                    alert["ticker"],
                    alert["message"],
                ),
            )

        self.refresh_history()

    def save(self):
        if not self.briefing:
            return
        try:
            briefing_id = save_daily_briefing(
                self.connection,
                self.briefing,
            )
            self.refresh_history()
            messagebox.showinfo(
                "Daily Briefing",
                f"Zapisano briefing nr {briefing_id}.",
            )
        except Exception as exc:
            messagebox.showerror("Daily Briefing", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in briefing_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    row["day_decision"],
                    f"{row['portfolio_value_pln']:,.2f}",
                    row["portfolio_score"],
                    f"{row['confidence']}%",
                    f"{row['available_cash']:,.2f}",
                    f"{row['reserve_pln']:,.2f}",
                    f"{row['planned_pln']:,.2f}",
                    row["market_score"],
                ),
            )
