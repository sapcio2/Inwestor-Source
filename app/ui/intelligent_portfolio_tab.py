from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.decision.intelligent_portfolio import (
    build_intelligent_portfolio,
    intelligent_plan_history,
    save_intelligent_plan,
)
from app.services.logging_service import LOG_PATH, log_exception


class IntelligentPortfolioTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.plan = None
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
            text="Inteligentny portfel i plan na jutro 3.9",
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
            text="Zapisz plan",
            command=self.save_plan,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Przelicz priorytety",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("value", "Wartość portfela"),
            ("score", "Ocena portfela"),
            ("confidence", "Pewność"),
            ("reserve", "Rezerwa"),
            ("planned", "Planowane zakupy"),
            ("actions", "Aktywne priorytety"),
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

        self.briefing_page = ttk.Frame(self.notebook, padding=8)
        self.priorities_page = ttk.Frame(self.notebook, padding=8)
        self.history_page = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.briefing_page, text="Briefing portfela")
        self.notebook.add(self.priorities_page, text="Priorytety")
        self.notebook.add(self.history_page, text="Historia planów")

        self._build_briefing()
        self._build_priorities()
        self._build_history()

    def _build_briefing(self):
        self.briefing_text = tk.Text(
            self.briefing_page,
            wrap="word",
            height=14,
        )
        briefing_scroll = ttk.Scrollbar(
            self.briefing_page,
            orient="vertical",
            command=self.briefing_text.yview,
        )
        self.briefing_text.configure(yscrollcommand=briefing_scroll.set)
        self.briefing_text.grid(row=0, column=0, sticky="nsew")
        briefing_scroll.grid(row=0, column=1, sticky="ns")
        self.briefing_page.rowconfigure(0, weight=1)
        self.briefing_page.columnconfigure(0, weight=1)

    def _build_priorities(self):
        panes = ttk.Panedwindow(self.priorities_page, orient="vertical")
        panes.pack(fill="both", expand=True)

        table_frame = ttk.Frame(panes)
        panes.add(table_frame, weight=4)

        columns = (
            "priority", "ticker", "name", "account", "action", "category",
            "score", "confidence", "price", "weight", "amount", "shares",
            "tranches", "event", "valuation", "signal"
        )
        headings = (
            "Priorytet", "Ticker", "Spółka", "Rachunek", "Działanie", "Kategoria",
            "Ocena", "Pewność", "Kurs", "Waga %", "Kwota PLN", "Akcje",
            "Transze", "Wydarzenie", "Margines %", "Sygnał"
        )
        widths = (
            70, 70, 155, 80, 180, 145, 65, 70, 80, 70, 100, 65,
            65, 160, 85, 115
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for col, heading, width in zip(columns, headings, widths):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        self.tree.tag_configure("buy", background="#cfe8cf")
        self.tree.tag_configure("limit", background="#e2f0d9")
        self.tree.tag_configure("watch", background="#fff2cc")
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
        self.tree.bind("<<TreeviewSelect>>", self.show_details)

        detail_frame = ttk.LabelFrame(
            panes,
            text="Uzasadnienie priorytetu",
            padding=7,
        )
        panes.add(detail_frame, weight=2)

        self.details = tk.Text(detail_frame, wrap="word", height=9)
        detail_scroll = ttk.Scrollbar(
            detail_frame,
            orient="vertical",
            command=self.details.yview,
        )
        self.details.configure(yscrollcommand=detail_scroll.set)
        self.details.grid(row=0, column=0, sticky="nsew")
        detail_scroll.grid(row=0, column=1, sticky="ns")
        detail_frame.rowconfigure(0, weight=1)
        detail_frame.columnconfigure(0, weight=1)

    def _build_history(self):
        self.history_tree = ttk.Treeview(
            self.history_page,
            columns=(
                "date", "value", "score", "confidence",
                "cash", "reserve", "planned"
            ),
            show="headings",
        )
        for col, heading, width in [
            ("date", "Data", 150),
            ("value", "Portfel", 130),
            ("score", "Ocena", 75),
            ("confidence", "Pewność", 85),
            ("cash", "Gotówka", 120),
            ("reserve", "Rezerwa", 120),
            ("planned", "Planowane", 120),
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
            self.plan = build_intelligent_portfolio(
                self.connection,
                cash,
            )
        except Exception as exc:
            log_exception("Inteligentny portfel 3.9", exc)
            messagebox.showerror(
                "Inteligentny portfel",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        plan = self.plan
        self.metrics["value"].set(f"{plan['portfolio_value']:,.2f} zł")
        self.metrics["score"].set(f"{plan['portfolio_score']}/100")
        self.metrics["confidence"].set(f"{plan['confidence']}%")
        self.metrics["reserve"].set(f"{plan['reserve']:,.2f} zł")
        self.metrics["planned"].set(f"{plan['planned']:,.2f} zł")
        self.metrics["actions"].set(str(len(plan["top_actions"])))

        lines = [
            "BRIEFING PORTFELA",
            "",
        ]
        lines.extend(f"• {item}" for item in plan["briefing"])
        lines.extend([
            "",
            "PRIORYTETY DZIAŁAŃ:",
        ])
        if plan["top_actions"]:
            for item in plan["top_actions"]:
                text = (
                    f"• {item['ticker']}: {item['action']} "
                    f"(ocena {item['score']}, pewność {item['confidence']}%)"
                )
                if item["recommended_amount_pln"] > 0:
                    text += (
                        f", {item['recommended_shares']} szt. za ok. "
                        f"{item['recommended_amount_pln']:,.2f} zł"
                    )
                lines.append(text)
        else:
            lines.append("• Brak pilnych działań. Utrzymuj plan i obserwuj.")

        lines.extend([
            "",
            "Plan jest mechaniczny i nie składa zleceń. "
            "Przed wykonaniem sprawdź kurs, raporty i własne założenia.",
        ])
        self.briefing_text.delete("1.0", "end")
        self.briefing_text.insert("1.0", "\n".join(lines))

        self.rows = plan["priorities"]
        self.tree.delete(*self.tree.get_children())

        for index, row in enumerate(self.rows):
            action = row["action"]
            if action == "KUP W TRANSZACH":
                tag = "buy"
            elif action == "USTAW LIMIT":
                tag = "limit"
            elif action in {
                "OGRANICZ RYZYKO",
                "ROZWAŻ REDUKCJĘ",
                "NIE ZWIĘKSZAJ",
            }:
                tag = "risk"
            elif action == "UZUPEŁNIJ DANE":
                tag = "data"
            else:
                tag = "watch"

            event_text = ""
            if row["event_days"] is not None:
                event_text = (
                    f"{row['event_type']} za {row['event_days']} dni"
                )

            valuation = (
                ""
                if row["valuation_margin_pct"] is None
                else f"{row['valuation_margin_pct']:+.2f}"
            )

            self.tree.insert(
                "",
                "end",
                iid=str(index),
                tags=(tag,),
                values=(
                    row["priority"],
                    row["ticker"],
                    row["name"],
                    row["account_type"],
                    row["action"],
                    row["category"],
                    row["score"],
                    f"{row['confidence']}%",
                    f"{row['current_price']:.4f}",
                    f"{row['current_weight_pct']:.2f}",
                    f"{row['recommended_amount_pln']:,.2f}",
                    row["recommended_shares"],
                    row["tranche_count"],
                    event_text,
                    valuation,
                    row["signal"],
                ),
            )

        self.details.delete("1.0", "end")
        self.details.insert(
            "1.0",
            "Wybierz pozycję, aby zobaczyć uzasadnienie priorytetu.",
        )
        self.refresh_history()

    def show_details(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows[int(selected[0])]

        lines = [
            f"{row['priority']}. {row['name']} ({row['ticker']})",
            f"Działanie: {row['action']}",
            f"Ocena: {row['score']}/100 | Pewność: {row['confidence']}%",
            f"Waga pozycji: {row['current_weight_pct']:.2f}%",
            f"Sygnał: {row['signal']}",
        ]
        if row["recommended_amount_pln"] > 0:
            lines.extend([
                f"Kwota: {row['recommended_amount_pln']:,.2f} zł",
                f"Liczba akcji: {row['recommended_shares']}",
                f"Liczba transz: {row['tranche_count']}",
            ])
        if row["event_days"] is not None:
            lines.append(
                f"Wydarzenie: {row['event_type']} za {row['event_days']} dni"
            )
        if row["valuation_margin_pct"] is not None:
            lines.append(
                f"Margines bezpieczeństwa: "
                f"{row['valuation_margin_pct']:+.2f}%"
            )

        lines.extend(["", "ARGUMENTY:"])
        lines.extend(
            f"• {item}"
            for item in (row["reasons"] or ["brak dodatkowych argumentów"])
        )
        lines.extend(["", "OSTRZEŻENIA:"])
        lines.extend(
            f"• {item}"
            for item in (row["warnings"] or ["brak istotnych ostrzeżeń"])
        )
        lines.extend([
            "",
            "To plan pomocniczy, a nie rekomendacja inwestycyjna.",
        ])

        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))

    def save_plan(self):
        if not self.plan:
            return
        try:
            plan_id = save_intelligent_plan(
                self.connection,
                self.plan,
            )
            self.refresh_history()
            messagebox.showinfo(
                "Inteligentny portfel",
                f"Zapisano plan nr {plan_id}.",
            )
        except Exception as exc:
            messagebox.showerror("Inteligentny portfel", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in intelligent_plan_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    f"{row['portfolio_value_pln']:,.2f}",
                    row["portfolio_score"],
                    f"{row['confidence']}%",
                    f"{row['available_cash']:,.2f}",
                    f"{row['reserve_pln']:,.2f}",
                    f"{row['planned_pln']:,.2f}",
                ),
            )
