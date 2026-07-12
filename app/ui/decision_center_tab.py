from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.decision.analytics_engine import (
    analyze_portfolio,
    save_snapshot,
    snapshot_history,
)
from app.services.logging_service import LOG_PATH, log_exception


class DecisionCenterTab(ttk.Frame):
    def __init__(self, parent, conn):
        super().__init__(parent, padding=12)
        self.conn = conn
        self.analysis = None
        self.rows = []
        self._build()
        self.refresh()

    def ensure_connection(self):
        try:
            self.conn.execute("SELECT 1").fetchone()
        except Exception:
            self.conn = connect()
            init_schema(self.conn)

    def _build(self):
        header = ttk.Frame(self)
        header.pack(fill="x", pady=(0, 8))

        ttk.Label(
            header,
            text="Centrum decyzji — Silnik analityczny 3.1",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz analizę",
            command=self.save_analysis,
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
            ("value", "Wartość portfela"),
            ("gain", "Wynik"),
            ("score", "Ocena"),
            ("confidence", "Pewność danych"),
            ("buy", "Dokupuj"),
            ("risk", "Wymaga uwagi"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=9)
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

        summary = ttk.LabelFrame(self, text="Raport decyzyjny", padding=8)
        summary.pack(fill="x", pady=(0, 8))
        self.summary_text = tk.Text(summary, height=6, wrap="word")
        self.summary_text.pack(fill="x")

        body = ttk.Panedwindow(self, orient="vertical")
        body.pack(fill="both", expand=True)

        table_frame = ttk.Frame(body)
        body.add(table_frame, weight=4)

        columns = (
            "rank", "ticker", "name", "account", "value", "gain", "weight",
            "quality", "valuation", "technical", "risk", "strategy",
            "score", "confidence", "decision",
        )
        headings = (
            "#", "Ticker", "Spółka", "Rachunek", "Wartość PLN", "Wynik PLN",
            "Waga %", "Jakość", "Wycena", "Technika", "Ryzyko", "Strategia",
            "Ocena", "Pewność", "Decyzja",
        )
        widths = (
            40, 70, 150, 70, 105, 95, 65, 65, 65, 65, 65, 70,
            65, 70, 215,
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="center")

        self.tree.tag_configure("buy", background="#cfe8cf")
        self.tree.tag_configure("hold", background="#e2f0d9")
        self.tree.tag_configure("watch", background="#fff2cc")
        self.tree.tag_configure("risk", background="#f4cccc")

        ybar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        xbar = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.tree.xview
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

        lower = ttk.Panedwindow(body, orient="horizontal")
        body.add(lower, weight=2)

        detail_frame = ttk.LabelFrame(lower, text="Uzasadnienie", padding=7)
        lower.add(detail_frame, weight=3)
        self.details = tk.Text(detail_frame, wrap="word", height=10)
        self.details.pack(fill="both", expand=True)

        history_frame = ttk.LabelFrame(lower, text="Historia ocen", padding=7)
        lower.add(history_frame, weight=2)
        self.history = ttk.Treeview(
            history_frame,
            columns=("date", "score", "confidence", "value", "positions"),
            show="headings",
            height=9,
        )
        for col, heading, width in [
            ("date", "Data", 145),
            ("score", "Ocena", 65),
            ("confidence", "Pewność", 70),
            ("value", "Wartość", 110),
            ("positions", "Pozycje", 65),
        ]:
            self.history.heading(col, text=heading)
            self.history.column(col, width=width, anchor="center")
        self.history.pack(fill="both", expand=True)

    def refresh(self):
        self.ensure_connection()
        try:
            self.analysis = analyze_portfolio(self.conn)
        except Exception as exc:
            log_exception("Silnik analityczny 3.1", exc)
            messagebox.showerror(
                "Centrum decyzji",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        data = self.analysis
        self.metrics["value"].set(f"{data['total_value']:,.2f} zł")
        self.metrics["gain"].set(f"{data['total_gain']:+,.2f} zł")
        self.metrics["score"].set(f"{data['portfolio_score']}/100")
        self.metrics["confidence"].set(f"{data['confidence']}%")
        self.metrics["buy"].set(str(len(data["groups"]["buy"])))
        self.metrics["risk"].set(str(len(data["groups"]["risk"])))

        self.rows = data["positions"]
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(self.rows, start=1):
            if row["decision"] == "DOKUPUJ ZGODNIE Z PLANEM":
                tag = "buy"
            elif row["decision"] == "TRZYMAJ":
                tag = "hold"
            elif row["decision"] == "OBSERWUJ":
                tag = "watch"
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
                    row["account_type"],
                    f"{row['value_pln']:,.2f}",
                    f"{row['unrealized_pln']:+,.2f}",
                    f"{row['weight_pct']:.2f}",
                    row["quality"]["score"],
                    row["valuation"]["score"],
                    row["technical"]["score"],
                    row["risk"]["score"],
                    row["strategy"]["score"],
                    row["total_score"],
                    f"{row['confidence']}%",
                    row["decision"],
                ),
            )

        self._show_summary()
        self._refresh_history()

    def _show_summary(self):
        data = self.analysis
        lines = [
            f"Ocena portfela: {data['portfolio_score']}/100 "
            f"(pewność danych {data['confidence']}%).",
        ]

        if data["best"]:
            lines.append(
                f"Najwyżej oceniona pozycja: {data['best']['name']} "
                f"({data['best']['total_score']}/100)."
            )
        if data["largest"]:
            lines.append(
                f"Największa pozycja: {data['largest']['name']} "
                f"({data['largest']['weight_pct']:.1f}% portfela)."
            )

        groups = data["groups"]
        lines.append(
            f"Dokupuj: {len(groups['buy'])}, trzymaj: {len(groups['hold'])}, "
            f"obserwuj: {len(groups['watch'])}, weryfikuj: {len(groups['risk'])}."
        )
        lines.extend(data["warnings"] or ["Brak ostrzeżeń ogólnych."])
        lines.append(
            "Oceny są mechaniczne i zależą od kompletności danych w aplikacji."
        )

        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", "\n".join(lines))

    def show_details(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows[int(selected[0])]

        lines = [
            f"{row['name']} ({row['ticker']})",
            f"Decyzja: {row['decision']}",
            f"Ocena łączna: {row['total_score']}/100 | "
            f"Pewność danych: {row['confidence']}%",
            f"Sygnał strategii: {row['watch_signal']}",
            "",
            "OCENY CZĄSTKOWE:",
        ]
        for key in ("quality", "valuation", "technical", "risk", "strategy"):
            dimension = row[key]
            availability = "" if dimension["available"] else " — dane niepełne"
            lines.append(
                f"• {dimension['name']}: {dimension['score']}/100{availability}"
            )
            for reason in dimension["reasons"][:3]:
                lines.append(f"   - {reason}")

        lines.append("")
        lines.append("NAJWAŻNIEJSZE ARGUMENTY:")
        lines.extend(f"• {item}" for item in row["key_reasons"])

        lines.append("")
        lines.append("RYZYKA:")
        if row["warnings"]:
            lines.extend(f"• {item}" for item in row["warnings"])
        else:
            lines.append("• Brak istotnych ostrzeżeń mechanicznych.")

        lines.extend([
            "",
            f"Dane analityczne: {row['data_age'] or 'brak daty'}",
            "To narzędzie wspomagające, a nie rekomendacja inwestycyjna.",
        ])

        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))

    def save_analysis(self):
        if not self.analysis:
            return
        try:
            snapshot_id = save_snapshot(self.conn, self.analysis)
            self._refresh_history()
            messagebox.showinfo(
                "Centrum decyzji",
                f"Zapisano analizę nr {snapshot_id}.",
            )
        except Exception as exc:
            log_exception("Zapis analizy portfela", exc)
            messagebox.showerror("Centrum decyzji", str(exc))

    def _refresh_history(self):
        self.history.delete(*self.history.get_children())
        for row in snapshot_history(self.conn):
            self.history.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    row["portfolio_score"],
                    f"{row['confidence']}%",
                    f"{row['portfolio_value_pln']:,.2f}",
                    row["position_count"],
                ),
            )
