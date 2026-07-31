from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.services.logging_service import log_exception
from app.services.fundamentals import (
    calculate_fundamental_score,
    refresh_all_fundamentals,
    save_fundamentals,
    update_combined_scores,
)


class FundamentalsEditor(tk.Toplevel):
    FIELDS = [
        ("pe", "C/Z"),
        ("pb", "C/WK"),
        ("ev_ebitda", "EV/EBITDA"),
        ("roe", "ROE %"),
        ("roa", "ROA %"),
        ("gross_margin", "Marża brutto %"),
        ("operating_margin", "Marża operacyjna %"),
        ("net_margin", "Marża netto %"),
        ("revenue_growth", "Wzrost przychodów %"),
        ("earnings_growth", "Wzrost zysku %"),
        ("debt_to_equity", "Dług/kapitał"),
        ("current_ratio", "Current ratio"),
        ("dividend_yield", "Stopa dywidendy %"),
        ("payout_ratio", "Payout ratio %"),
        ("beta", "Beta"),
    ]

    def __init__(self, parent, connection, ticker, market=""):
        super().__init__(parent)
        self.connection = connection
        self.ticker = ticker
        self.market = str(market or "").strip().upper()
        self.result = False
        self.title(f"Dane fundamentalne — {ticker}")
        self.resizable(False, False)

        row = connection.execute(
            "SELECT * FROM fundamentals WHERE ticker=?",
            (ticker,),
        ).fetchone()

        self.entries = {}
        for index, (key, label) in enumerate(self.FIELDS):
            ttk.Label(self, text=label).grid(
                row=index,
                column=0,
                sticky="w",
                padx=8,
                pady=3,
            )
            entry = ttk.Entry(self, width=22)
            entry.grid(row=index, column=1, padx=8, pady=3)
            if row is not None and row[key] is not None:
                entry.insert(0, str(row[key]))
            self.entries[key] = entry

        ttk.Label(self, text="Sektor").grid(
            row=len(self.FIELDS),
            column=0,
            sticky="w",
            padx=8,
            pady=3,
        )
        self.sector = ttk.Entry(self, width=22)
        self.sector.grid(row=len(self.FIELDS), column=1, padx=8, pady=3)
        if row is not None:
            self.sector.insert(0, row["sector"] or "")

        ttk.Label(self, text="Branża").grid(
            row=len(self.FIELDS) + 1,
            column=0,
            sticky="w",
            padx=8,
            pady=3,
        )
        self.industry = ttk.Entry(self, width=22)
        self.industry.grid(row=len(self.FIELDS) + 1, column=1, padx=8, pady=3)
        if row is not None:
            self.industry.insert(0, row["industry"] or "")

        buttons = ttk.Frame(self)
        buttons.grid(
            row=len(self.FIELDS) + 2,
            column=0,
            columnspan=2,
            pady=10,
        )
        ttk.Button(buttons, text="Zapisz", command=self.save).pack(
            side="left",
            padx=4,
        )
        ttk.Button(buttons, text="Anuluj", command=self.destroy).pack(
            side="left",
            padx=4,
        )

        self.transient(parent)
        self.grab_set()

    @staticmethod
    def parse_optional(text):
        value = text.strip().replace(",", ".")
        if not value:
            return None
        return float(value)

    def save(self):
        try:
            data = {
                key: self.parse_optional(entry.get())
                for key, entry in self.entries.items()
            }
        except ValueError:
            messagebox.showerror(
                "Fundamenty",
                "Wartości liczbowe mają nieprawidłowy format.",
                parent=self,
            )
            return

        data.update(
            {
                "sector": self.sector.get().strip(),
                "industry": self.industry.get().strip(),
                "market_cap": None,
                "enterprise_value": None,
                "free_cash_flow": None,
                "operating_cash_flow": None,
                "total_revenue": None,
                "net_income": None,
                "source": "RĘCZNIE",
            }
        )
        score, rating = calculate_fundamental_score(data)
        data["fundamental_score"] = score
        data["fundamental_rating"] = rating

        instrument = self.connection.execute(
            """
            SELECT ticker,name,market,currency
            FROM instruments
            WHERE ticker=?
              AND (? = "" OR UPPER(market)=?)
            """,
            (self.ticker, self.market, self.market),
        ).fetchone()

        if instrument is None:
            scanner = self.connection.execute(
                """
                SELECT ticker,name,market,currency,provider_ticker
                FROM scanner_results
                WHERE UPPER(ticker)=UPPER(?)
                  AND (? = "" OR UPPER(market)=?)
                """,
                (self.ticker, self.market, self.market),
            ).fetchone()
            if scanner is None:
                messagebox.showerror(
                    "Fundamenty",
                    "Nie znaleziono instrumentu.",
                    parent=self,
                )
                return
            name = scanner["name"]
            market = scanner["market"]
            currency = scanner["currency"]
            provider = scanner["provider_ticker"]
        else:
            name = instrument["name"]
            market = instrument["market"]
            currency = instrument["currency"]
            provider = ""

        save_fundamentals(
            self.connection,
            self.ticker,
            name,
            market,
            currency,
            provider,
            data,
        )
        update_combined_scores(self.connection)
        self.result = True
        self.destroy()


class FundamentalsTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self._build()
        self.refresh()

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        self.refresh_button = ttk.Button(
            toolbar,
            text="Pobierz fundamenty",
            command=self.start_refresh,
        )
        self.refresh_button.pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Edytuj ręcznie",
            command=self.edit_selected,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Przelicz ranking łączny",
            command=self.recalculate,
        ).pack(side="left", padx=3)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(toolbar, textvariable=self.status_var).pack(
            side="left",
            padx=15,
        )

        filters = ttk.LabelFrame(self, text="Filtry", padding=8)
        filters.pack(fill="x", pady=(0, 8))

        ttk.Label(filters, text="Rynek").grid(row=0, column=0, padx=4)
        self.market_var = tk.StringVar(value="WSZYSTKIE")
        ttk.Combobox(
            filters,
            textvariable=self.market_var,
            state="readonly",
            values=["WSZYSTKIE", "GPW", "USA", "XETRA"],
            width=12,
        ).grid(row=0, column=1, padx=4)

        ttk.Label(filters, text="Min. fundamenty").grid(
            row=0,
            column=2,
            padx=4,
        )
        self.min_score_var = tk.StringVar(value="0")
        ttk.Entry(filters, textvariable=self.min_score_var, width=8).grid(
            row=0,
            column=3,
            padx=4,
        )

        ttk.Label(filters, text="Szukaj").grid(row=0, column=4, padx=4)
        self.search_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.search_var, width=18).grid(
            row=0,
            column=5,
            padx=4,
        )

        ttk.Button(filters, text="Zastosuj", command=self.refresh).grid(
            row=0,
            column=6,
            padx=8,
        )

        columns = (
            "rank",
            "ticker",
            "name",
            "market",
            "fund_score",
            "fund_rating",
            "technical",
            "combined",
            "combined_rating",
            "pe",
            "pb",
            "ev",
            "roe",
            "margin",
            "revenue_growth",
            "earnings_growth",
            "debt",
            "dividend",
            "sector",
            "updated",
        )
        headings = (
            "#",
            "Ticker",
            "Spółka",
            "Rynek",
            "Fund.",
            "Ocena fundamentów",
            "Technika",
            "Łącznie",
            "Ocena łączna",
            "C/Z",
            "C/WK",
            "EV/EBITDA",
            "ROE %",
            "Marża netto %",
            "Przychody %",
            "Zysk %",
            "Dług/kapitał",
            "Dywidenda %",
            "Sektor",
            "Aktualizacja",
        )
        widths = (
            45, 70, 155, 65, 60, 130, 70, 65, 110, 65, 65, 80,
            70, 90, 85, 75, 90, 85, 135, 140,
        )

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings",
        )
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="center")

        self.tree.tag_configure("top", background="#d9ead3")
        self.tree.tag_configure("good", background="#e2f0d9")
        self.tree.tag_configure("watch", background="#fff2cc")
        self.tree.tag_configure("weak", background="#f4cccc")

        ybar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.tree.yview,
        )
        xbar = ttk.Scrollbar(
            container,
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
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", lambda event: self.edit_selected())

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def start_refresh(self):
        self.refresh_button.configure(state="disabled")
        self.status_var.set("Pobieranie danych fundamentalnych…")
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        connection = connect()
        init_schema(connection)
        try:
            result = refresh_all_fundamentals(connection)
            update_combined_scores(connection)
            connection.close()
            self.after(0, lambda: self._success(result))
        except Exception as exc:
            connection.close()
            self.after(0, lambda: self._error(str(exc)))

    def _success(self, result):
        self.refresh_button.configure(state="normal")
        self.status_var.set(
            f"Zaktualizowano {result['updated']}/{result['total']}"
        )
        self.refresh()

        text = (
            f"Zaktualizowano: {result['updated']}\n"
            f"Łącznie instrumentów: {result['total']}"
        )
        if result["failed"]:
            preview = result["failed"][:20]
            text += "\n\nNie pobrano:\n" + "\n".join(preview)
            if len(result["failed"]) > 20:
                text += f"\n…oraz {len(result['failed']) - 20} kolejnych."
            messagebox.showwarning("Fundamenty", text)
        else:
            messagebox.showinfo("Fundamenty", text)

    def _error(self, error):
        self.refresh_button.configure(state="normal")
        self.status_var.set("Błąd pobierania")
        messagebox.showerror("Fundamenty", error)

    def recalculate(self):
        update_combined_scores(self.connection)
        self.refresh()
        messagebox.showinfo(
            "Ranking",
            "Przeliczono ranking techniczno-fundamentalny.",
        )

    def edit_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo(
                "Fundamenty",
                "Najpierw wybierz spółkę.",
            )
            return

        ticker = self.tree.item(selected[0], "values")[1]
        market = self.tree.item(selected[0], "values")[3]
        dialog = FundamentalsEditor(
            self,
            self.connection,
            ticker,
            market,
        )
        self.wait_window(dialog)
        if dialog.result:
            self.refresh()

    @staticmethod
    def fmt(value, decimals=2):
        if value is None:
            return "—"
        return f"{float(value):.{decimals}f}"

    def refresh(self):
        self.ensure_connection()
        try:
            minimum = float(self.min_score_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror(
                "Fundamenty",
                "Minimalna ocena musi być liczbą.",
            )
            return

        sql = """
            SELECT
                f.*,
                s.score AS technical_score,
                c.combined_score,
                c.combined_rating
            FROM fundamentals f
            LEFT JOIN scanner_results s
              ON UPPER(s.ticker)=UPPER(f.ticker)
             AND UPPER(s.market)=UPPER(f.market)
            LEFT JOIN combined_scores c ON c.ticker=f.ticker
            WHERE f.fundamental_score >= ?
        """
        params = [minimum]

        if self.market_var.get() != "WSZYSTKIE":
            sql += " AND f.market=?"
            params.append(self.market_var.get())

        search = self.search_var.get().strip()
        if search:
            sql += " AND (f.ticker LIKE ? OR f.name LIKE ?)"
            params.extend([f"%{search}%", f"%{search}%"])

        sql += """
            ORDER BY
                COALESCE(c.combined_score, f.fundamental_score) DESC,
                f.ticker
        """
        rows = self.connection.execute(sql, params).fetchall()

        self.tree.delete(*self.tree.get_children())

        for rank, row in enumerate(rows, start=1):
            combined = row["combined_score"]
            score_for_tag = (
                int(combined)
                if combined is not None
                else int(row["fundamental_score"])
            )
            if score_for_tag >= 85:
                tag = "top"
            elif score_for_tag >= 72:
                tag = "good"
            elif score_for_tag >= 58:
                tag = "watch"
            elif score_for_tag < 42:
                tag = "weak"
            else:
                tag = ""

            self.tree.insert(
                "",
                "end",
                tags=(tag,) if tag else (),
                values=(
                    rank,
                    row["ticker"],
                    row["name"],
                    row["market"],
                    row["fundamental_score"],
                    row["fundamental_rating"],
                    "—"
                    if row["technical_score"] is None
                    else int(row["technical_score"]),
                    "—" if combined is None else int(combined),
                    row["combined_rating"] or "—",
                    self.fmt(row["pe"]),
                    self.fmt(row["pb"]),
                    self.fmt(row["ev_ebitda"]),
                    self.fmt(row["roe"]),
                    self.fmt(row["net_margin"]),
                    self.fmt(row["revenue_growth"]),
                    self.fmt(row["earnings_growth"]),
                    self.fmt(row["debt_to_equity"]),
                    self.fmt(row["dividend_yield"]),
                    row["sector"] or "—",
                    row["updated_at"],
                ),
            )
