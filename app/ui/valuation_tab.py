from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.decision.valuation_engine import (
    save_valuation,
    valuation_history,
    value_company,
    value_portfolio,
)
from app.services.logging_service import LOG_PATH, log_exception


class ValuationTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.rows = []
        self.current_valuation = None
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
            text="Wycena spółek i wartość godziwa 3.5",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz wycenę",
            command=self.save_selected,
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Przelicz portfel",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right", padx=3)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("count", "Wycenione spółki"),
            ("undervalued", "Poniżej wartości"),
            ("margin", "Najwyższy margines"),
            ("confidence", "Śr. pewność"),
            ("missing", "Brak wyceny"),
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

        body = ttk.Panedwindow(self, orient="vertical")
        body.pack(fill="both", expand=True)

        table_frame = ttk.Frame(body)
        body.add(table_frame, weight=4)

        columns = (
            "rank", "ticker", "name", "price", "conservative",
            "base", "optimistic", "margin", "upside", "confidence", "rating"
        )
        headings = (
            "#", "Ticker", "Spółka", "Kurs", "Konserwatywna",
            "Bazowa", "Optymistyczna", "Margines %", "Potencjał %",
            "Pewność", "Ocena wyceny"
        )
        widths = (40, 70, 170, 85, 105, 95, 105, 90, 90, 75, 230)

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
        )
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="center")

        self.tree.tag_configure("cheap", background="#cfe8cf")
        self.tree.tag_configure("fair", background="#fff2cc")
        self.tree.tag_configure("expensive", background="#f4cccc")
        self.tree.tag_configure("missing", background="#eeeeee")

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

        methods_frame = ttk.LabelFrame(
            lower,
            text="Metody wyceny",
            padding=7,
        )
        lower.add(methods_frame, weight=3)

        self.methods_tree = ttk.Treeview(
            methods_frame,
            columns=("method", "value", "weight", "confidence", "available"),
            show="headings",
            height=8,
        )
        for col, heading, width in [
            ("method", "Metoda", 130),
            ("value", "Wartość godziwa", 120),
            ("weight", "Waga", 75),
            ("confidence", "Pewność", 85),
            ("available", "Dostępna", 80),
        ]:
            self.methods_tree.heading(col, text=heading)
            self.methods_tree.column(col, width=width, anchor="center")
        self.methods_tree.pack(fill="both", expand=True)

        detail_frame = ttk.LabelFrame(
            lower,
            text="Założenia i ostrzeżenia",
            padding=7,
        )
        lower.add(detail_frame, weight=3)
        self.details = tk.Text(detail_frame, wrap="word", height=10)
        self.details.pack(fill="both", expand=True)

        history_frame = ttk.LabelFrame(
            lower,
            text="Historia zapisanych wycen",
            padding=7,
        )
        lower.add(history_frame, weight=2)
        self.history_tree = ttk.Treeview(
            history_frame,
            columns=("date", "ticker", "price", "fair", "margin", "confidence"),
            show="headings",
            height=8,
        )
        for col, heading, width in [
            ("date", "Data", 135),
            ("ticker", "Ticker", 70),
            ("price", "Kurs", 75),
            ("fair", "Wartość", 80),
            ("margin", "Margines %", 85),
            ("confidence", "Pewność", 80),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True)

    def refresh(self):
        self.ensure_connection()
        try:
            self.rows = value_portfolio(self.connection)
        except Exception as exc:
            log_exception("Wycena portfela 3.5", exc)
            messagebox.showerror(
                "Wycena spółek",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.tree.delete(*self.tree.get_children())
        valid = [row for row in self.rows if row["confidence"] > 0]
        undervalued = [
            row for row in valid if row["margin_of_safety_pct"] > 0
        ]
        missing = [row for row in self.rows if row["confidence"] == 0]

        self.metrics["count"].set(str(len(valid)))
        self.metrics["undervalued"].set(str(len(undervalued)))
        self.metrics["margin"].set(
            f"{max((row['margin_of_safety_pct'] for row in valid), default=0):+.1f}%"
        )
        self.metrics["confidence"].set(
            f"{sum(row['confidence'] for row in valid) / len(valid):.0f}%"
            if valid else "—"
        )
        self.metrics["missing"].set(str(len(missing)))

        for index, row in enumerate(self.rows, start=1):
            margin = row["margin_of_safety_pct"]
            if row["confidence"] == 0:
                tag = "missing"
            elif margin >= 12:
                tag = "cheap"
            elif margin >= -10:
                tag = "fair"
            else:
                tag = "expensive"

            self.tree.insert(
                "",
                "end",
                iid=str(index - 1),
                tags=(tag,),
                values=(
                    index,
                    row["ticker"],
                    row["name"],
                    f"{row['current_price']:.4f}",
                    f"{row['conservative_value']:.4f}",
                    f"{row['base_value']:.4f}",
                    f"{row['optimistic_value']:.4f}",
                    f"{row['margin_of_safety_pct']:+.2f}",
                    f"{row['upside_pct']:+.2f}",
                    f"{row['confidence']}%",
                    row["rating"],
                ),
            )
        self.refresh_history()

    def show_details(self, event=None):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows[int(selected[0])]
        self.current_valuation = row

        self.methods_tree.delete(*self.methods_tree.get_children())
        for method in row["methods"]:
            self.methods_tree.insert(
                "",
                "end",
                values=(
                    method["method"],
                    f"{method['fair_value']:.4f}",
                    f"{method['weight'] * 100:.0f}%",
                    f"{method['confidence']}%",
                    "tak" if method["available"] else "nie",
                ),
            )

        lines = [
            f"{row['name']} ({row['ticker']})",
            f"Kurs: {row['current_price']:.4f} {row['currency']}",
            f"Wartość godziwa: {row['fair_value']:.4f} {row['currency']}",
            f"Przedział: {row['conservative_value']:.4f} – "
            f"{row['optimistic_value']:.4f}",
            f"Margines bezpieczeństwa: {row['margin_of_safety_pct']:+.2f}%",
            f"Pewność: {row['confidence']}%",
            f"Ocena: {row['rating']}",
            "",
            "METODY:",
        ]
        for method in row["methods"]:
            lines.append(
                f"• {method['method']}: "
                + (
                    f"{method['fair_value']:.4f}"
                    if method["available"] else "brak danych"
                )
            )
            for assumption in method["assumptions"]:
                lines.append(f"   - {assumption}")
            for warning in method["warnings"]:
                lines.append(f"   ! {warning}")

        lines.append("")
        lines.append("OSTRZEŻENIA:")
        if row["warnings"]:
            lines.extend(f"• {warning}" for warning in row["warnings"])
        else:
            lines.append("• Brak dodatkowych ostrzeżeń.")

        lines.extend([
            "",
            "Wycena jest modelem pomocniczym. Nie stanowi rekomendacji "
            "i nie zastępuje pełnej analizy sprawozdań finansowych.",
        ])

        self.details.delete("1.0", "end")
        self.details.insert("1.0", "\n".join(lines))

    def save_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo(
                "Wycena spółek",
                "Najpierw wybierz spółkę.",
            )
            return
        row = self.rows[int(selected[0])]
        if row["confidence"] == 0:
            messagebox.showwarning(
                "Wycena spółek",
                "Nie można zapisać wyceny bez danych.",
            )
            return
        try:
            valuation_id = save_valuation(self.connection, row)
            self.refresh_history()
            messagebox.showinfo(
                "Wycena spółek",
                f"Zapisano wycenę nr {valuation_id}.",
            )
        except Exception as exc:
            log_exception("Zapis wyceny", exc)
            messagebox.showerror("Wycena spółek", str(exc))

    def refresh_history(self):
        self.history_tree.delete(*self.history_tree.get_children())
        for row in valuation_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                values=(
                    row["created_at"],
                    row["ticker"],
                    f"{row['current_price']:.4f}",
                    f"{row['fair_value']:.4f}",
                    f"{row['margin_of_safety_pct']:+.2f}",
                    f"{row['confidence']}%",
                ),
            )
