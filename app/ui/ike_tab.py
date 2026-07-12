from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.services.ike import (
    get_ike_settings,
    ike_summary,
    save_ike_setting,
)


class IkeTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=14)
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
        controls = ttk.LabelFrame(self, text="Ustawienia IKE", padding=10)
        controls.pack(fill="x", pady=(0, 10))

        settings = get_ike_settings(self.connection)
        self.year_var = tk.StringVar(value=str(int(settings["year"])))
        self.limit_var = tk.StringVar(value=str(settings["annual_limit"]))
        self.reserve_var = tk.StringVar(
            value=str(settings["target_cash_reserve_pct"])
        )

        for index, (label, var, width) in enumerate([
            ("Rok", self.year_var, 8),
            ("Roczny limit wpłat PLN", self.limit_var, 16),
            ("Docelowa rezerwa gotówki %", self.reserve_var, 12),
        ]):
            ttk.Label(controls, text=label).grid(
                row=0, column=index * 2, padx=5, pady=5, sticky="w"
            )
            ttk.Entry(controls, textvariable=var, width=width).grid(
                row=0, column=index * 2 + 1, padx=5, pady=5
            )

        ttk.Button(
            controls,
            text="Zapisz ustawienia",
            command=self.save_settings,
            style="Accent.TButton",
        ).grid(row=0, column=6, padx=10)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 10))
        self.metrics = {}
        for index, (key, label) in enumerate([
            ("value", "Wartość IKE"),
            ("gain", "Wynik"),
            ("deposits", "Wpłaty netto w roku"),
            ("remaining", "Pozostały limit"),
            ("used", "Wykorzystanie limitu"),
            ("count", "Pozycje"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=10)
            box.grid(row=0, column=index, padx=4, sticky="nsew")
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, style="Metric.TLabel").pack()
            self.metrics[key] = var

        self.progress = ttk.Progressbar(
            self,
            maximum=100,
            mode="determinate",
        )
        self.progress.pack(fill="x", pady=(0, 12))

        self.tree = ttk.Treeview(
            self,
            columns=(
                "ticker", "name", "shares", "avg", "price",
                "value", "gain", "return"
            ),
            show="headings",
        )
        for column, heading, width in [
            ("ticker", "Ticker", 80),
            ("name", "Spółka", 180),
            ("shares", "Akcje", 90),
            ("avg", "Śr. cena", 90),
            ("price", "Kurs", 90),
            ("value", "Wartość PLN", 115),
            ("gain", "Wynik PLN", 105),
            ("return", "Zwrot %", 85),
        ]:
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="center")
        self.tree.pack(fill="both", expand=True)

        self.note = ttk.Label(
            self,
            text=(
                "Roczny limit nie jest wpisany na stałe. Uzupełnij go zgodnie "
                "z aktualnym limitem obowiązującym w wybranym roku."
            ),
            style="Muted.TLabel",
            wraplength=1000,
        )
        self.note.pack(anchor="w", pady=(10, 0))

    def save_settings(self):
        try:
            year = int(float(self.year_var.get().replace(",", ".")))
            limit = float(self.limit_var.get().replace(",", "."))
            reserve = float(self.reserve_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("IKE", "Wartości mają nieprawidłowy format.")
            return

        save_ike_setting(self.connection, "year", year)
        save_ike_setting(self.connection, "annual_limit", limit)
        save_ike_setting(
            self.connection,
            "target_cash_reserve_pct",
            reserve,
        )
        self.refresh()

    def refresh(self):
        self.ensure_connection()
        data = ike_summary(self.connection)

        self.metrics["value"].set(f"{data['portfolio_value']:,.2f} zł")
        self.metrics["gain"].set(f"{data['gain']:+,.2f} zł")
        self.metrics["deposits"].set(f"{data['net_deposits']:,.2f} zł")
        self.metrics["remaining"].set(f"{data['remaining_limit']:,.2f} zł")
        self.metrics["used"].set(f"{data['used_pct']:.1f}%")
        self.metrics["count"].set(str(data["position_count"]))
        self.progress["value"] = min(100, data["used_pct"])

        self.tree.delete(*self.tree.get_children())
        for row in data["positions"]:
            self.tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["name"],
                    f"{row['shares']:.2f}",
                    f"{row['avg_price']:.4f}",
                    f"{row['current_price']:.4f}",
                    f"{row['value_pln']:,.2f}",
                    f"{row['unrealized_pln']:+,.2f}",
                    f"{row['return_pct']:+.2f}",
                ),
            )
