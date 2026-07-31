from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.config import REPORTS_DIR
from app.database.db import connect, init_schema
from app.services.logging_service import log_exception
from app.ui.scanner_universe_dialog import ScannerUniverseDialog
from app.services.scanner import (
    export_results_csv,
    get_scan_profile_names,
    load_results,
    run_scan,
    scan_profile_size,
)


class ScannerTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self._build()
        self.refresh_results()

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(
            toolbar,
            text="Profil:",
        ).pack(side="left", padx=(0, 4))

        self.profile_var = tk.StringVar(value="Wszystkie")
        self.profile_combo = ttk.Combobox(
            toolbar,
            textvariable=self.profile_var,
            values=get_scan_profile_names(),
            state="readonly",
            width=22,
        )
        self.profile_combo.pack(side="left", padx=(0, 6))
        self.profile_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self.update_profile_count(),
        )

        self.profile_count_var = tk.StringVar(value="")
        ttk.Label(
            toolbar,
            textvariable=self.profile_count_var,
        ).pack(side="left", padx=(0, 10))

        self.scan_button = ttk.Button(
            toolbar,
            text="Uruchom skaner",
            command=self.start_scan,
        )
        self.scan_button.pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Edytuj listę spółek",
            command=self.open_universe,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Eksport CSV",
            command=self.export_csv,
        ).pack(side="right", padx=3)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(toolbar, textvariable=self.status_var).pack(
            side="left", padx=15
        )

        filters = ttk.LabelFrame(self, text="Filtry rankingu", padding=8)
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

        ttk.Label(filters, text="Min. ocena").grid(row=0, column=2, padx=4)
        self.score_var = tk.StringVar(value="0")
        ttk.Entry(filters, textvariable=self.score_var, width=8).grid(
            row=0, column=3, padx=4
        )

        ttk.Label(filters, text="Sygnał").grid(row=0, column=4, padx=4)
        self.signal_var = tk.StringVar(value="WSZYSTKIE")
        ttk.Combobox(
            filters,
            textvariable=self.signal_var,
            state="readonly",
            values=[
                "WSZYSTKIE",
                "MOCNY KANDYDAT",
                "OBSERWUJ / KUP",
                "OBSERWUJ",
                "NEUTRALNIE",
                "SŁABY / UNIKAJ",
            ],
            width=20,
        ).grid(row=0, column=5, padx=4)

        ttk.Label(filters, text="Szukaj").grid(row=0, column=6, padx=4)
        self.search_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.search_var, width=18).grid(
            row=0, column=7, padx=4
        )

        ttk.Button(
            filters,
            text="Zastosuj",
            command=self.refresh_results,
        ).grid(row=0, column=8, padx=8)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate(
            [
                ("count", "Wyniki"),
                ("strong", "Mocni kandydaci"),
                ("buy", "Obserwuj / kup"),
                ("average", "Średnia ocena"),
                ("updated", "Ostatni skan"),
            ]
        ):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, font=("Sans", 12, "bold")).pack()
            self.metrics[key] = var

        columns = (
            "rank",
            "ticker",
            "name",
            "market",
            "price",
            "score",
            "signal",
            "trend",
            "rsi",
            "ema20",
            "ema50",
            "ema200",
            "volume",
            "support",
            "resistance",
            "distance",
            "upside",
            "time",
        )
        headings = (
            "#",
            "Ticker",
            "Spółka",
            "Rynek",
            "Kurs",
            "Ocena",
            "Sygnał",
            "Trend",
            "RSI",
            "EMA20",
            "EMA50",
            "EMA200",
            "Wolumen x",
            "Wsparcie",
            "Opór",
            "Do wsparcia %",
            "Do oporu %",
            "Aktualizacja",
        )
        widths = (
            45, 75, 160, 65, 85, 65, 125, 90, 65, 85, 85, 85,
            85, 85, 85, 100, 90, 145,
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

        self.tree.tag_configure("strong", background="#d9ead3")
        self.tree.tag_configure("buy", background="#e2f0d9")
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

        self.update_profile_count()

    def update_profile_count(self):
        try:
            count = scan_profile_size(self.profile_var.get())
        except Exception as exc:
            self.profile_count_var.set("—")
            self.status_var.set(f"Błąd profilu: {exc}")
            return

        suffix = "instrument" if count == 1 else "instrumentów"
        self.profile_count_var.set(f"{count} {suffix}")

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def start_scan(self):
        profile = self.profile_var.get()

        try:
            count = scan_profile_size(profile)
        except Exception as exc:
            messagebox.showerror(
                "Skaner rynku",
                f"Nie udało się przygotować profilu.\n\n{exc}",
            )
            return

        if count == 0:
            messagebox.showinfo(
                "Skaner rynku",
                "Wybrany profil nie zawiera instrumentów.",
            )
            return

        self.scan_button.configure(state="disabled")
        self.profile_combo.configure(state="disabled")
        self.status_var.set(
            f"Skanowanie profilu {profile} ({count})…"
        )
        threading.Thread(
            target=self._scan_worker,
            args=(profile,),
            daemon=True,
        ).start()

    def _scan_worker(self, profile):
        connection = connect()
        init_schema(connection)
        try:
            result = run_scan(
                connection,
                profile=profile,
            )
            connection.close()
            self.after(0, lambda: self._scan_success(result))
        except Exception as exc:
            connection.close()
            self.after(0, lambda: self._scan_error(str(exc)))

    def _scan_success(self, result):
        self.scan_button.configure(state="normal")
        self.profile_combo.configure(state="readonly")
        self.status_var.set(
            f"Gotowe [{result['profile']}]: "
            f"{result['success']}/{result['total']} instrumentów"
        )
        self.refresh_results()

        text = (
            f"Przeskanowano poprawnie: {result['success']}\n"
            f"Lista instrumentów: {result['total']}"
        )
        if result["failed"]:
            text += "\n\nNie pobrano:\n" + "\n".join(result["failed"])
            messagebox.showwarning("Skaner rynku", text)
        else:
            messagebox.showinfo("Skaner rynku", text)

    def _scan_error(self, error):
        self.scan_button.configure(state="normal")
        self.profile_combo.configure(state="readonly")
        self.status_var.set("Błąd skanera")
        messagebox.showerror("Skaner rynku", error)

    def refresh_results(self):
        self.ensure_connection()
        try:
            minimum_score = float(self.score_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Skaner", "Minimalna ocena musi być liczbą.")
            return

        rows = load_results(
            self.connection,
            market=self.market_var.get(),
            minimum_score=minimum_score,
            signal_filter=self.signal_var.get(),
            search=self.search_var.get().strip(),
        )
        self.current_rows = rows

        self.tree.delete(*self.tree.get_children())

        for rank, row in enumerate(rows, start=1):
            score = int(row["score"])
            if score >= 80:
                tag = "strong"
            elif score >= 68:
                tag = "buy"
            elif score >= 55:
                tag = "watch"
            elif score < 40:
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
                    f"{row['price']:.4f}",
                    score,
                    row["scan_signal"],
                    row["trend"],
                    f"{row['rsi']:.1f}",
                    f"{row['ema20']:.4f}",
                    f"{row['ema50']:.4f}",
                    f"{row['ema200']:.4f}",
                    f"{row['volume_ratio']:.2f}",
                    f"{row['support']:.4f}",
                    f"{row['resistance']:.4f}",
                    f"{row['distance_support_pct']:.2f}",
                    f"{row['upside_resistance_pct']:.2f}",
                    row["scan_time"],
                ),
            )

        count = len(rows)
        strong = sum(1 for row in rows if row["scan_signal"] == "MOCNY KANDYDAT")
        buy = sum(1 for row in rows if row["scan_signal"] == "OBSERWUJ / KUP")
        average = (
            sum(float(row["score"]) for row in rows) / count if count else 0
        )
        updated = rows[0]["scan_time"] if rows else "—"

        self.metrics["count"].set(str(count))
        self.metrics["strong"].set(str(strong))
        self.metrics["buy"].set(str(buy))
        self.metrics["average"].set(f"{average:.1f}")
        self.metrics["updated"].set(updated)

    def open_universe(self):
        dialog = ScannerUniverseDialog(self)
        self.wait_window(dialog)
        if dialog.saved:
            self.status_var.set("Lista spółek została zapisana. Uruchom skaner ponownie.")

    def export_csv(self):
        rows = getattr(self, "current_rows", [])
        if not rows:
            messagebox.showinfo("Eksport", "Brak wyników do eksportu.")
            return

        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = filedialog.asksaveasfilename(
            title="Eksport rankingu skanera",
            initialdir=str(REPORTS_DIR),
            initialfile="ranking_skanera.csv",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not destination:
            return

        export_results_csv(rows, Path(destination))
        messagebox.showinfo("Eksport", f"Zapisano:\n{destination}")
