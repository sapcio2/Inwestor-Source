from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.core.services.account_type import AccountType
from app.database.db import connect, init_schema
from app.decision.capital_management import (
    capital_plan,
    capital_plan_history,
    save_capital_plan,
    save_settings,
    settings,
)
from app.services.logging_service import LOG_PATH, log_exception


class CapitalManagementTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.plan = None
        self._build()
        self.load_settings()
        self.calculate()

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
            text="Zarządzanie kapitałem i wielkością pozycji 3.7",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz plan",
            command=self.save_plan,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Przelicz",
            command=self.calculate,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        controls = ttk.LabelFrame(
            self,
            text="Parametry kapitału",
            padding=8,
        )
        controls.pack(fill="x", pady=(0, 8))

        self.vars = {
            "available_cash": tk.StringVar(value="40000"),
            "portfolio_risk_pct": tk.StringVar(),
            "max_position_pct": tk.StringVar(),
            "min_cash_reserve_pct": tk.StringVar(),
            "safe_kelly_multiplier": tk.StringVar(),
            "default_stop_pct": tk.StringVar(),
            "max_single_tranche_pct": tk.StringVar(),
            "ike_max_share_pct": tk.StringVar(),
        }

        labels = [
            ("Gotówka PLN", "available_cash"),
            ("Ryzyko na pozycję %", "portfolio_risk_pct"),
            ("Maks. waga pozycji %", "max_position_pct"),
            ("Rezerwa gotówki %", "min_cash_reserve_pct"),
            ("Mnożnik Kelly", "safe_kelly_multiplier"),
            ("Domyślny stop %", "default_stop_pct"),
            ("Maks. transza %", "max_single_tranche_pct"),
            ("Maks. udział IKE %", "ike_max_share_pct"),
        ]

        for index, (label, key) in enumerate(labels):
            row = index // 4
            col = (index % 4) * 2
            ttk.Label(controls, text=label).grid(
                row=row, column=col, padx=4, pady=4, sticky="e"
            )
            ttk.Entry(
                controls,
                textvariable=self.vars[key],
                width=11,
            ).grid(row=row, column=col + 1, padx=4, pady=4)

        ttk.Button(
            controls,
            text="Zapisz ustawienia",
            command=self.save_config,
        ).grid(row=2, column=0, columnspan=8, pady=(6, 0))

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("portfolio", "Wartość portfela"),
            ("cash", "Gotówka"),
            ("reserve", "Rezerwa"),
            ("deployable", "Do wykorzystania"),
            ("planned", "Planowane zakupy"),
            ("remaining", "Pozostanie"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=3)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=var,
                style="Metric.TLabel",
                wraplength=150,
                justify="center",
            ).pack()
            self.metrics[key] = var

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.sizing_page = ttk.Frame(self.notebook, padding=8)
        self.rebalance_page = ttk.Frame(self.notebook, padding=8)
        self.accounts_page = ttk.Frame(self.notebook, padding=8)
        self.history_page = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.sizing_page, text="Wielkość pozycji")
        self.notebook.add(self.rebalance_page, text="Rebalancing")
        self.notebook.add(self.accounts_page, text="Rachunki i IKE")
        self.notebook.add(self.history_page, text="Historia planów")

        self._build_sizing()
        self._build_rebalance()
        self._build_accounts()
        self._build_history()

    def _build_sizing(self):
        columns = (
            "ticker", "name", "account", "price", "weight", "target",
            "max_weight", "stop", "risk_share", "score", "confidence",
            "kelly", "amount", "shares", "tranches", "tranche", "projected", "action"
        )
        headings = (
            "Ticker", "Spółka", "Rachunek", "Kurs", "Waga %", "Cel %",
            "Maks. %", "Stop", "Ryzyko/akcję", "Ocena", "Pewność",
            "Safe Kelly %", "Kwota PLN", "Akcje", "Transze", "Kwota transzy",
            "Waga po %", "Działanie"
        )
        widths = (
            70, 155, 80, 80, 70, 65, 65, 80, 90, 65, 70,
            85, 105, 70, 65, 105, 80, 155
        )

        panes = ttk.Panedwindow(self.sizing_page, orient="vertical")
        panes.pack(fill="both", expand=True)

        frame = ttk.Frame(panes)
        panes.add(frame, weight=4)

        self.sizing_tree = ttk.Treeview(
            frame,
            columns=columns,
            show="headings",
        )
        for col, heading, width in zip(columns, headings, widths):
            self.sizing_tree.heading(col, text=heading)
            self.sizing_tree.column(col, width=width, anchor="center")
        self.sizing_tree.tag_configure("buy", background="#cfe8cf")
        self.sizing_tree.tag_configure("wait", background="#fff2cc")
        self.sizing_tree.tag_configure("stop", background="#f4cccc")

        ybar = ttk.Scrollbar(frame, orient="vertical", command=self.sizing_tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=self.sizing_tree.xview)
        self.sizing_tree.configure(
            yscrollcommand=ybar.set,
            xscrollcommand=xbar.set,
        )
        self.sizing_tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        detail_frame = ttk.LabelFrame(
            panes,
            text="Uzasadnienie — przeciągnij separator, aby zmienić wysokość",
            padding=7,
        )
        panes.add(detail_frame, weight=2)

        detail_inner = ttk.Frame(detail_frame)
        detail_inner.pack(fill="both", expand=True)
        self.details = tk.Text(detail_inner, height=8, wrap="word")
        details_scroll = ttk.Scrollbar(
            detail_inner,
            orient="vertical",
            command=self.details.yview,
        )
        self.details.configure(yscrollcommand=details_scroll.set)
        self.details.grid(row=0, column=0, sticky="nsew")
        details_scroll.grid(row=0, column=1, sticky="ns")
        detail_inner.rowconfigure(0, weight=1)
        detail_inner.columnconfigure(0, weight=1)

        self.sizing_tree.bind("<<TreeviewSelect>>", self.show_details)

    def _build_rebalance(self):
        self.rebalance_tree = ttk.Treeview(
            self.rebalance_page,
            columns=("ticker", "name", "account", "current", "target", "gap", "status", "amount"),
            show="headings",
        )
        for col, heading, width in [
            ("ticker", "Ticker", 80),
            ("name", "Spółka", 170),
            ("account", "Rachunek", 90),
            ("current", "Waga obecna %", 115),
            ("target", "Waga docelowa %", 115),
            ("gap", "Różnica pp.", 100),
            ("status", "Status", 115),
            ("amount", "Sugerowana kwota", 140),
        ]:
            self.rebalance_tree.heading(col, text=heading)
            self.rebalance_tree.column(col, width=width, anchor="center")
        self.rebalance_tree.pack(fill="both", expand=True)

    def _build_accounts(self):
        self.accounts_tree = ttk.Treeview(
            self.accounts_page,
            columns=("account", "value", "share"),
            show="headings",
        )
        for col, heading, width in [
            ("account", "Typ rachunku", 160),
            ("value", "Wartość PLN", 150),
            ("share", "Udział portfela %", 150),
        ]:
            self.accounts_tree.heading(col, text=heading)
            self.accounts_tree.column(col, width=width, anchor="center")
        self.accounts_tree.pack(fill="x")

        self.accounts_info = tk.Text(
            self.accounts_page,
            height=10,
            wrap="word",
        )
        self.accounts_info.pack(fill="both", expand=True, pady=(8, 0))

    def _build_history(self):
        self.history_tree = ttk.Treeview(
            self.history_page,
            columns=("date", "cash", "reserve", "planned", "remaining", "portfolio"),
            show="headings",
        )
        for col, heading, width in [
            ("date", "Data", 150),
            ("cash", "Gotówka", 120),
            ("reserve", "Rezerwa", 120),
            ("planned", "Planowane", 120),
            ("remaining", "Pozostało", 120),
            ("portfolio", "Portfel", 130),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True)

    @staticmethod
    def number(value: str, label: str) -> float:
        try:
            return float(value.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{label}” musi być liczbą.") from exc

    def load_settings(self):
        self.ensure_connection()
        current = settings(self.connection)
        for key, value in current.items():
            if key in self.vars:
                self.vars[key].set(str(value))

    def save_config(self):
        try:
            values = {
                key: self.number(self.vars[key].get(), key)
                for key in self.vars
                if key != "available_cash"
            }
            save_settings(self.connection, values)
            messagebox.showinfo(
                "Zarządzanie kapitałem",
                "Ustawienia zostały zapisane.",
            )
            self.calculate()
        except Exception as exc:
            messagebox.showerror("Zarządzanie kapitałem", str(exc))

    def calculate(self):
        self.ensure_connection()
        try:
            available_cash = self.number(
                self.vars["available_cash"].get(),
                "Gotówka",
            )
            self.plan = capital_plan(self.connection, available_cash)
        except Exception as exc:
            log_exception("Zarządzanie kapitałem 3.7", exc)
            messagebox.showerror(
                "Zarządzanie kapitałem",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        plan = self.plan
        self.metrics["portfolio"].set(f"{plan['portfolio_value']:,.2f} zł")
        self.metrics["cash"].set(f"{plan['available_cash']:,.2f} zł")
        self.metrics["reserve"].set(f"{plan['reserve']:,.2f} zł")
        self.metrics["deployable"].set(f"{plan['deployable']:,.2f} zł")
        self.metrics["planned"].set(f"{plan['planned']:,.2f} zł")
        self.metrics["remaining"].set(f"{plan['remaining']:,.2f} zł")

        self.sizing_tree.delete(*self.sizing_tree.get_children())
        for index, row in enumerate(plan["positions"]):
            if row["recommended_amount_pln"] > 0 and row["action"] == "KUP W TRANSZACH":
                tag = "buy"
            elif row["recommended_amount_pln"] > 0:
                tag = "wait"
            else:
                tag = "stop"
            self.sizing_tree.insert(
                "",
                "end",
                iid=str(index),
                tags=(tag,),
                values=(
                    row["ticker"],
                    row["name"],
                    row["account_type"],
                    f"{row['current_price']:.4f}",
                    f"{row['current_weight_pct']:.2f}",
                    f"{row['target_weight_pct']:.2f}",
                    f"{row['max_weight_pct']:.2f}",
                    f"{row['stop_price']:.4f}",
                    f"{row['risk_per_share']:.4f}",
                    row["score"],
                    f"{row['confidence']}%",
                    f"{row['safe_kelly_pct']:.2f}",
                    f"{row['recommended_amount_pln']:,.2f}",
                    row["recommended_shares"],
                    row["tranche_count"],
                    f"{row['tranche_amount_pln']:,.2f}",
                    f"{row['projected_weight_pct']:.2f}",
                    row["action"],
                ),
            )

        self.rebalance_tree.delete(*self.rebalance_tree.get_children())
        for row in plan["rebalance"]:
            self.rebalance_tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["name"],
                    row["account_type"],
                    f"{row['current_weight_pct']:.2f}",
                    f"{row['target_weight_pct']:.2f}",
                    f"{row['gap_pct']:+.2f}",
                    row["status"],
                    f"{row['suggested_amount_pln']:,.2f}",
                ),
            )

        self.accounts_tree.delete(*self.accounts_tree.get_children())
        total = plan["portfolio_value"]
        for account, value in sorted(plan["account_totals"].items()):
            share = value / total * 100 if total > 0 else 0.0
            self.accounts_tree.insert(
                "",
                "end",
                values=(account, f"{value:,.2f}", f"{share:.2f}"),
            )

        ike_share = 0.0
        for account, value in plan["account_totals"].items():
            if account.upper() == AccountType.IKE and total > 0:
                ike_share = value / total * 100
        ike_limit = plan["settings"]["ike_max_share_pct"]
        self.accounts_info.delete("1.0", "end")
        self.accounts_info.insert(
            "1.0",
            "KONTROLA RACHUNKÓW\n\n"
            f"Udział IKE: {ike_share:.2f}%\n"
            f"Ustawiony limit udziału IKE: {ike_limit:.2f}%\n\n"
            + (
                "IKE osiągnęło limit — nowe środki kieruj na rachunek zwykły."
                if ike_share >= ike_limit
                else "IKE pozostaje poniżej ustawionego limitu."
            )
            + "\n\nProgram nie kontroluje ustawowego rocznego limitu wpłat IKE. "
              "Ten limit należy prowadzić w module IKE."
        )
        self.refresh_history()

    def show_details(self, event=None):
        if not self.plan:
            return
        selected = self.sizing_tree.selection()
        if not selected:
            return
        row = self.plan["positions"][int(selected[0])]
        lines = [
            f"{row['name']} ({row['ticker']})",
            f"Działanie: {row['action']}",
            f"Rekomendowana kwota: {row['recommended_amount_pln']:,.2f} zł",
            f"Liczba akcji: {row['recommended_shares']}",
            f"Transze: {row['tranche_count']} × "
            f"{row['tranche_amount_pln']:,.2f} zł",
            f"Waga po zakupie: {row['projected_weight_pct']:.2f}%",
            "",
            "UZASADNIENIE:",
        ]
        lines.extend(f"• {item}" for item in row["reasons"])
        lines.append("")
        lines.append("OSTRZEŻENIA:")
        lines.extend(
            f"• {item}" for item in (
                row["warnings"] or ["brak dodatkowych ostrzeżeń"]
            )
        )
        lines.extend([
            "",
            "Wielkość pozycji jest ograniczona jednocześnie przez ryzyko, "
            "wagę docelową, bezpieczny Kelly i dostępną gotówkę.",
            "Wynik nie jest rekomendacją ani automatycznym zleceniem.",
        ])
        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))

    def save_plan(self):
        if not self.plan:
            return
        try:
            plan_id = save_capital_plan(self.connection, self.plan)
            self.refresh_history()
            messagebox.showinfo(
                "Zarządzanie kapitałem",
                f"Zapisano plan nr {plan_id}.",
            )
        except Exception as exc:
            messagebox.showerror("Zarządzanie kapitałem", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in capital_plan_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    f"{row['available_cash']:,.2f}",
                    f"{row['reserve_pln']:,.2f}",
                    f"{row['planned_pln']:,.2f}",
                    f"{row['remaining_pln']:,.2f}",
                    f"{row['portfolio_value_pln']:,.2f}",
                ),
            )
