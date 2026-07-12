from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.decision.opportunity_scanner import (
    save_opportunity_scan,
    scan_history,
    scan_opportunities,
)
from app.services.logging_service import LOG_PATH, log_exception


class OpportunityScannerTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.scan = None
        self.rows = []
        self.filtered_rows = []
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
            text="Inteligentna watchlista i ranking okazji 3.8",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz skan",
            command=self.save_scan,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Skanuj",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("count", "Spółki"),
            ("now", "Okazje teraz"),
            ("near", "Blisko okazji"),
            ("risk", "Ryzyko"),
            ("confidence", "Śr. pewność"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=3)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=var,
                style="Metric.TLabel",
                justify="center",
            ).pack()
            self.metrics[key] = var

        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 6))
        ttk.Label(filters, text="Kategoria").pack(side="left")
        self.category_var = tk.StringVar(value="WSZYSTKIE")
        ttk.Combobox(
            filters,
            textvariable=self.category_var,
            state="readonly",
            width=22,
            values=[
                "WSZYSTKIE",
                "OKAZJA TERAZ",
                "BLISKO OKAZJI",
                "OBSERWUJ",
                "TRZYMAJ / WERYFIKUJ",
                "RYZYKO",
                "UZUPEŁNIJ DANE",
                "NISKI PRIORYTET",
            ],
        ).pack(side="left", padx=5)

        self.portfolio_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            filters,
            text="Tylko portfel",
            variable=self.portfolio_only,
            command=self.apply_filter,
        ).pack(side="left", padx=6)

        self.watchlist_only = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            filters,
            text="Tylko watchlista",
            variable=self.watchlist_only,
            command=self.apply_filter,
        ).pack(side="left", padx=6)

        ttk.Button(
            filters,
            text="Zastosuj",
            command=self.apply_filter,
        ).pack(side="left", padx=4)

        panes = ttk.Panedwindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)

        table_frame = ttk.Frame(panes)
        panes.add(table_frame, weight=4)

        columns = (
            "rank", "ticker", "name", "portfolio", "watchlist", "price",
            "technical", "fundamental", "valuation", "risk", "strategy",
            "score", "confidence", "signal", "category"
        )
        headings = (
            "#", "Ticker", "Spółka", "Portfel", "Watchlista", "Kurs",
            "Technika", "Fundamenty", "Wycena", "Ryzyko", "Strategia",
            "Ocena", "Pewność", "Sygnał", "Kategoria"
        )
        widths = (
            40, 70, 160, 65, 75, 85, 70, 85, 70, 65, 70,
            65, 70, 115, 170
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for col, heading, width in zip(columns, headings, widths):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=width, anchor="center")

        self.tree.tag_configure("now", background="#cfe8cf")
        self.tree.tag_configure("near", background="#e2f0d9")
        self.tree.tag_configure("watch", background="#fff2cc")
        self.tree.tag_configure("risk", background="#f4cccc")
        self.tree.tag_configure("missing", background="#eeeeee")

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

        lower = ttk.Panedwindow(panes, orient="horizontal")
        panes.add(lower, weight=2)

        details_frame = ttk.LabelFrame(
            lower,
            text="Dlaczego ta ocena?",
            padding=7,
        )
        lower.add(details_frame, weight=3)
        self.details = tk.Text(details_frame, wrap="word", height=10)
        details_scroll = ttk.Scrollbar(
            details_frame,
            orient="vertical",
            command=self.details.yview,
        )
        self.details.configure(yscrollcommand=details_scroll.set)
        self.details.grid(row=0, column=0, sticky="nsew")
        details_scroll.grid(row=0, column=1, sticky="ns")
        details_frame.rowconfigure(0, weight=1)
        details_frame.columnconfigure(0, weight=1)

        history_frame = ttk.LabelFrame(
            lower,
            text="Historia skanów",
            padding=7,
        )
        lower.add(history_frame, weight=2)
        self.history_tree = ttk.Treeview(
            history_frame,
            columns=("date", "count", "now", "near", "risk", "confidence"),
            show="headings",
            height=9,
        )
        for col, heading, width in [
            ("date", "Data", 145),
            ("count", "Spółki", 65),
            ("now", "Teraz", 60),
            ("near", "Blisko", 60),
            ("risk", "Ryzyko", 60),
            ("confidence", "Pewność", 70),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True)

    def refresh(self):
        self.ensure_connection()
        try:
            self.scan = scan_opportunities(self.connection)
        except Exception as exc:
            log_exception("Inteligentna watchlista 3.8", exc)
            messagebox.showerror(
                "Inteligentna watchlista",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.rows = self.scan["rows"]
        self.metrics["count"].set(str(self.scan["count"]))
        self.metrics["now"].set(str(self.scan["opportunities_now"]))
        self.metrics["near"].set(str(self.scan["near_opportunities"]))
        self.metrics["risk"].set(str(self.scan["risk_count"]))
        self.metrics["confidence"].set(f"{self.scan['average_confidence']}%")
        self.apply_filter()
        self.refresh_history()

    def apply_filter(self):
        category = self.category_var.get()
        rows = self.rows
        if category != "WSZYSTKIE":
            rows = [row for row in rows if row["category"] == category]
        if self.portfolio_only.get():
            rows = [row for row in rows if row["in_portfolio"]]
        if self.watchlist_only.get():
            rows = [row for row in rows if row["in_watchlist"]]

        self.filtered_rows = rows
        self.tree.delete(*self.tree.get_children())

        for index, row in enumerate(rows, start=1):
            if row["category"] == "OKAZJA TERAZ":
                tag = "now"
            elif row["category"] == "BLISKO OKAZJI":
                tag = "near"
            elif row["category"] in {"OBSERWUJ", "TRZYMAJ / WERYFIKUJ"}:
                tag = "watch"
            elif row["category"] == "UZUPEŁNIJ DANE":
                tag = "missing"
            else:
                tag = "risk"

            self.tree.insert(
                "",
                "end",
                iid=str(index - 1),
                tags=(tag,),
                values=(
                    index,
                    row["ticker"],
                    row["name"],
                    "tak" if row["in_portfolio"] else "",
                    "tak" if row["in_watchlist"] else "",
                    f"{row['current_price']:.4f}",
                    row["technical_score"],
                    row["fundamental_score"],
                    row["valuation_score"],
                    row["risk_score"],
                    row["strategy_score"],
                    row["opportunity_score"],
                    f"{row['confidence']}%",
                    row["signal"],
                    row["category"],
                ),
            )

        self.details.delete("1.0", "end")
        if not rows:
            self.details.insert(
                "1.0",
                "Brak spółek spełniających wybrany filtr.",
            )
        else:
            self.details.insert(
                "1.0",
                "Wybierz spółkę w tabeli, aby zobaczyć uzasadnienie. "
                "Ranking obejmuje portfel oraz aktywną watchlistę.",
            )

    def show_details(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.filtered_rows[int(selected[0])]

        lines = [
            f"{row['name']} ({row['ticker']})",
            f"Kategoria: {row['category']}",
            f"Ocena okazji: {row['opportunity_score']}/100",
            f"Pewność danych: {row['confidence']}%",
            f"Sygnał strategii: {row['signal']}",
            "",
            "OCENY:",
            f"• Technika: {row['technical_score']}/100",
            f"• Fundamenty: {row['fundamental_score']}/100",
            f"• Wycena: {row['valuation_score']}/100",
            f"• Ryzyko: {row['risk_score']}/100",
            f"• Strategia: {row['strategy_score']}/100",
            "",
            "ARGUMENTY ZA:",
        ]
        lines.extend(
            f"• {reason}"
            for reason in (row["reasons"] or ["brak silnych argumentów"])
        )
        lines.append("")
        lines.append("OSTRZEŻENIA:")
        lines.extend(
            f"• {warning}"
            for warning in (row["warnings"] or ["brak istotnych ostrzeżeń"])
        )
        lines.extend([
            "",
            "Ranking jest mechanicznym narzędziem pomocniczym. "
            "Nie jest rekomendacją inwestycyjną.",
        ])

        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))

    def save_scan(self):
        if not self.scan:
            return
        try:
            scan_id = save_opportunity_scan(self.connection, self.scan)
            self.refresh_history()
            messagebox.showinfo(
                "Inteligentna watchlista",
                f"Zapisano skan nr {scan_id}.",
            )
        except Exception as exc:
            messagebox.showerror("Inteligentna watchlista", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in scan_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    row["instrument_count"],
                    row["opportunities_now"],
                    row["near_opportunities"],
                    row["risk_count"],
                    f"{row['average_confidence']}%",
                ),
            )
