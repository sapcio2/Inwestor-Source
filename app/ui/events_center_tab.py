from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.services.events_center import (
    broker_dividend_register,
    dividend_summary,
    event_center,
    event_summary,
    external_dividends,
    mark_past_events,
    refresh_all_events,
)
from app.services.logging_service import LOG_PATH, log_exception


class EventsCenterTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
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
            text="Centrum wydarzeń i dywidend 3.4",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Pobierz wydarzenia",
            command=self.download,
            style="Accent.TButton",
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Odśwież",
            command=self.refresh,
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("today", "Wydarzenia dziś"),
            ("week", "Najbliższe 7 dni"),
            ("month", "Najbliższe 30 dni"),
            ("portfolio", "Dla portfela"),
            ("year_net", "Dywidendy netto w roku"),
            ("payments", "Wypłaty w rejestrze"),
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

        self.events_page = ttk.Frame(self.notebook, padding=8)
        self.dividends_page = ttk.Frame(self.notebook, padding=8)
        self.history_page = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.events_page, text="Najbliższe wydarzenia")
        self.notebook.add(self.dividends_page, text="Dywidendy z brokera")
        self.notebook.add(self.history_page, text="Historia dywidend spółek")

        self._build_events()
        self._build_dividends()
        self._build_external_history()

    def _build_events(self):
        controls = ttk.Frame(self.events_page)
        controls.pack(fill="x")
        ttk.Label(controls, text="Zakres").pack(side="left")
        self.range_var = tk.StringVar(value="30 dni")
        ttk.Combobox(
            controls,
            textvariable=self.range_var,
            state="readonly",
            values=["Dzisiaj", "7 dni", "30 dni", "Po terminie", "Wszystkie"],
            width=14,
        ).pack(side="left", padx=5)
        self.holdings_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            controls,
            text="Tylko posiadane spółki",
            variable=self.holdings_only,
            command=self.refresh_events,
        ).pack(side="left", padx=8)
        ttk.Button(
            controls,
            text="Zastosuj",
            command=self.refresh_events,
        ).pack(side="left", padx=3)

        columns = (
            "date", "days", "ticker", "company", "type",
            "amount", "currency", "portfolio", "watchlist",
            "urgency", "source", "status"
        )
        headings = (
            "Data", "Za ile", "Ticker", "Spółka", "Wydarzenie",
            "Kwota/akcję", "Waluta", "Portfel", "Watchlista",
            "Alert", "Źródło", "Status"
        )
        widths = (95, 65, 70, 165, 200, 90, 65, 65, 75, 100, 95, 95)

        frame = ttk.Frame(self.events_page)
        frame.pack(fill="both", expand=True, pady=6)
        self.events_tree = ttk.Treeview(
            frame, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.events_tree.heading(col, text=heading)
            self.events_tree.column(col, width=width, anchor="center")
        self.events_tree.tag_configure("today", background="#f4cccc")
        self.events_tree.tag_configure("week", background="#fff2cc")
        self.events_tree.tag_configure("later", background="#e2f0d9")
        self.events_tree.tag_configure("past", background="#eeeeee")

        ybar = ttk.Scrollbar(frame, orient="vertical", command=self.events_tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=self.events_tree.xview)
        self.events_tree.configure(
            yscrollcommand=ybar.set, xscrollcommand=xbar.set
        )
        self.events_tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

    def _build_dividends(self):
        self.dividend_summary_var = tk.StringVar(value="")
        ttk.Label(
            self.dividends_page,
            textvariable=self.dividend_summary_var,
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 6))

        columns = (
            "date", "ticker", "company", "account", "gross",
            "tax", "net", "currency", "rate", "shares"
        )
        headings = (
            "Data", "Ticker", "Spółka", "Rachunek", "Brutto",
            "Podatek", "Netto", "Waluta", "Na akcję", "Akcje uprawnione"
        )
        widths = (95, 70, 170, 80, 95, 90, 95, 65, 85, 105)
        self.dividends_tree = ttk.Treeview(
            self.dividends_page, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.dividends_tree.heading(col, text=heading)
            self.dividends_tree.column(col, width=width, anchor="center")
        self.dividends_tree.pack(fill="both", expand=True)

    def _build_external_history(self):
        ttk.Label(
            self.history_page,
            text=(
                "Historia pobrana od dostawcy może być niepełna. "
                "Rejestr brokera pozostaje źródłem faktycznie otrzymanych wypłat."
            ),
            style="Muted.TLabel",
            wraplength=1000,
        ).pack(anchor="w", pady=(0, 6))

        columns = (
            "ticker", "company", "ex_date", "payment",
            "amount", "currency", "source", "updated"
        )
        headings = (
            "Ticker", "Spółka", "Dzień bez dywidendy", "Wypłata",
            "Kwota/akcję", "Waluta", "Źródło", "Aktualizacja"
        )
        widths = (70, 180, 130, 100, 100, 65, 90, 145)
        self.external_tree = ttk.Treeview(
            self.history_page, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.external_tree.heading(col, text=heading)
            self.external_tree.column(col, width=width, anchor="center")
        self.external_tree.pack(fill="both", expand=True)

    def download(self):
        self.ensure_connection()
        try:
            result = refresh_all_events(self.connection)
            self.refresh()
            text = (
                f"Spółki: {result['tickers']}\n"
                f"Wydarzenia: {result['events']}\n"
                f"Rekordy dywidend: {result['dividends']}"
            )
            if result["errors"]:
                text += "\n\nProblemy:\n" + "\n".join(result["errors"][:15])
                messagebox.showwarning("Centrum wydarzeń", text)
            else:
                messagebox.showinfo("Centrum wydarzeń", text)
        except Exception as exc:
            log_exception("Pobieranie wydarzeń 3.4", exc)
            messagebox.showerror(
                "Centrum wydarzeń",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )

    def refresh(self):
        self.ensure_connection()
        mark_past_events(self.connection)
        events = event_summary(self.connection)
        dividends = dividend_summary(self.connection)

        self.metrics["today"].set(str(events["today"]))
        self.metrics["week"].set(str(events["week"]))
        self.metrics["month"].set(str(events["month"]))
        self.metrics["portfolio"].set(str(events["portfolio"]))
        self.metrics["year_net"].set(f"{dividends['year_net_pln']:,.2f} zł")
        self.metrics["payments"].set(str(dividends["payments"]))

        self.refresh_events()
        self.refresh_dividends()
        self.refresh_external()

    def refresh_events(self):
        value = self.range_var.get()
        if value == "Dzisiaj":
            days_from, days_to = 0, 0
        elif value == "7 dni":
            days_from, days_to = 0, 7
        elif value == "Po terminie":
            days_from, days_to = -3650, -1
        elif value == "Wszystkie":
            days_from, days_to = -3650, 3650
        else:
            days_from, days_to = 0, 30

        rows = event_center(
            self.connection,
            days_from,
            days_to,
            self.holdings_only.get(),
        )
        self.events_tree.delete(*self.events_tree.get_children())
        for row in rows:
            days = int(row["days"])
            if days < 0:
                tag = "past"
            elif days == 0:
                tag = "today"
            elif days <= 7:
                tag = "week"
            else:
                tag = "later"

            amount = (
                ""
                if row["amount_per_share"] is None
                else f"{float(row['amount_per_share']):.4f}"
            )
            self.events_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    row["event_date"],
                    days,
                    row["ticker"],
                    row["company_name"],
                    row["event_type"],
                    amount,
                    row["currency"],
                    "tak" if row["in_portfolio"] else "",
                    "tak" if row["in_watchlist"] else "",
                    row["urgency"],
                    row["source"],
                    row["status"],
                ),
            )

    def refresh_dividends(self):
        summary = dividend_summary(self.connection)
        self.dividend_summary_var.set(
            f"Brutto PLN: {summary['gross_pln']:,.2f} | "
            f"Podatek PLN: {summary['tax_pln']:,.2f} | "
            f"Netto PLN: {summary['net_pln']:,.2f} | "
            f"Spółki: {summary['companies']}"
        )

        self.dividends_tree.delete(*self.dividends_tree.get_children())
        for row in broker_dividend_register(self.connection):
            self.dividends_tree.insert(
                "",
                "end",
                values=(
                    row["date"],
                    row["ticker"],
                    row["company"],
                    row["account_type"],
                    f"{row['gross']:,.2f}",
                    f"{row['tax']:,.2f}",
                    f"{row['net']:,.2f}",
                    row["currency"],
                    (
                        f"{row['rate_per_share']:.4f}"
                        if row["rate_per_share"] else ""
                    ),
                    (
                        f"{row['shares_estimated']:.2f}"
                        if row["shares_estimated"] else ""
                    ),
                ),
            )

    def refresh_external(self):
        self.external_tree.delete(*self.external_tree.get_children())
        for row in external_dividends(self.connection):
            self.external_tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["company_name"],
                    row["ex_date"],
                    row["payment_date"],
                    f"{row['amount_per_share']:.4f}",
                    row["currency"],
                    row["source"],
                    row["updated_at"],
                ),
            )
