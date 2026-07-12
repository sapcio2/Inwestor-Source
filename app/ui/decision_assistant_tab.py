from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.config import REPORTS_DIR
from app.database.db import connect, init_schema
from app.services.decision_assistant import (
    analysis_history,
    analyze_decision,
    available_tickers,
    save_analysis,
)
from app.services.logging_service import LOG_PATH, log_exception


class DecisionAssistantTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self.current_analysis = None
        self.symbol_map = {}
        self._build()
        self.refresh_symbols()
        self.refresh_history()

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            self.connection = connect()
            init_schema(self.connection)

    def _build(self):
        controls = ttk.LabelFrame(
            self,
            text="Scenariusz decyzji",
            padding=10,
        )
        controls.pack(fill="x", pady=(0, 8))

        ttk.Label(controls, text="Spółka").grid(
            row=0,
            column=0,
            sticky="w",
            padx=5,
            pady=5,
        )
        self.ticker_var = tk.StringVar()
        self.ticker_combo = ttk.Combobox(
            controls,
            textvariable=self.ticker_var,
            state="readonly",
            width=34,
        )
        self.ticker_combo.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(controls, text="Planowana liczba akcji").grid(
            row=0,
            column=2,
            sticky="w",
            padx=5,
            pady=5,
        )
        self.shares_var = tk.StringVar(value="0")
        ttk.Entry(
            controls,
            textvariable=self.shares_var,
            width=12,
        ).grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(controls, text="Dostępna gotówka PLN").grid(
            row=0,
            column=4,
            sticky="w",
            padx=5,
            pady=5,
        )
        self.cash_var = tk.StringVar(value="10000")
        ttk.Entry(
            controls,
            textvariable=self.cash_var,
            width=14,
        ).grid(row=0, column=5, padx=5, pady=5)

        ttk.Label(controls, text="Maks. waga pozycji %").grid(
            row=0,
            column=6,
            sticky="w",
            padx=5,
            pady=5,
        )
        self.max_weight_var = tk.StringVar(value="12")
        ttk.Entry(
            controls,
            textvariable=self.max_weight_var,
            width=10,
        ).grid(row=0, column=7, padx=5, pady=5)

        ttk.Label(controls, text="Bufor przed wydarzeniem — dni").grid(
            row=1,
            column=0,
            sticky="w",
            padx=5,
            pady=5,
        )
        self.event_days_var = tk.StringVar(value="7")
        ttk.Entry(
            controls,
            textvariable=self.event_days_var,
            width=10,
        ).grid(row=1, column=1, sticky="w", padx=5, pady=5)

        ttk.Button(
            controls,
            text="Przeanalizuj",
            command=self.analyze,
        ).grid(row=1, column=5, padx=5, pady=5)

        ttk.Button(
            controls,
            text="Zapisz analizę",
            command=self.save,
        ).grid(row=1, column=6, padx=5, pady=5)

        ttk.Button(
            controls,
            text="Eksport raportu",
            command=self.export_report,
        ).grid(row=1, column=7, padx=5, pady=5)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        specs = [
            ("decision", "Decyzja"),
            ("confidence", "Pewność reguł"),
            ("combined", "Ocena łączna"),
            ("watch", "Watchlista"),
            ("weight", "Waga po zakupie"),
            ("cost", "Koszt zakupu"),
        ]
        for index, (key, label) in enumerate(specs):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(
                box,
                textvariable=var,
                font=("Sans", 12, "bold"),
                wraplength=190,
                justify="center",
            ).pack()
            self.metrics[key] = var

        body = ttk.Panedwindow(self, orient="horizontal")
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        body.add(left, weight=3)

        ttk.Label(
            left,
            text="Kontrola warunków",
            font=("Sans", 11, "bold"),
        ).pack(anchor="w")

        self.checks_tree = ttk.Treeview(
            left,
            columns=("area", "status", "details"),
            show="headings",
            height=12,
        )
        for column, heading, width in [
            ("area", "Obszar", 130),
            ("status", "Status", 100),
            ("details", "Szczegóły", 460),
        ]:
            self.checks_tree.heading(column, text=heading)
            self.checks_tree.column(column, width=width, anchor="center")

        self.checks_tree.tag_configure("ok", background="#d9ead3")
        self.checks_tree.tag_configure("warn", background="#fff2cc")
        self.checks_tree.tag_configure("bad", background="#f4cccc")
        self.checks_tree.pack(fill="both", expand=True, pady=(4, 8))

        ttk.Label(
            left,
            text="Uzasadnienie",
            font=("Sans", 11, "bold"),
        ).pack(anchor="w")
        self.report_text = tk.Text(left, wrap="word", height=18)
        self.report_text.pack(fill="both", expand=True, pady=(4, 0))

        right = ttk.Frame(body)
        body.add(right, weight=2)

        ttk.Label(
            right,
            text="Dane spółki i scenariusza",
            font=("Sans", 11, "bold"),
        ).pack(anchor="w")

        self.details_tree = ttk.Treeview(
            right,
            columns=("field", "value"),
            show="headings",
            height=18,
        )
        self.details_tree.heading("field", text="Pole")
        self.details_tree.heading("value", text="Wartość")
        self.details_tree.column("field", width=190, anchor="w")
        self.details_tree.column("value", width=220, anchor="center")
        self.details_tree.pack(fill="x", pady=(4, 8))

        ttk.Label(
            right,
            text="Historia zapisanych analiz",
            font=("Sans", 11, "bold"),
        ).pack(anchor="w")

        self.history_tree = ttk.Treeview(
            right,
            columns=(
                "date",
                "ticker",
                "shares",
                "decision",
                "score",
                "weight",
            ),
            show="headings",
            height=14,
        )
        for column, heading, width in [
            ("date", "Data", 140),
            ("ticker", "Ticker", 65),
            ("shares", "Akcje", 65),
            ("decision", "Decyzja", 180),
            ("score", "Ocena", 65),
            ("weight", "Waga po %", 85),
        ]:
            self.history_tree.heading(column, text=heading)
            self.history_tree.column(column, width=width, anchor="center")
        self.history_tree.pack(fill="both", expand=True, pady=(4, 0))
        self.history_tree.bind("<Double-1>", lambda event: self.show_history_item())

    def refresh_symbols(self):
        self.ensure_connection()
        items = available_tickers(self.connection)
        self.symbol_map = {
            f"{item['ticker']} — {item['name']}": item["ticker"]
            for item in items
        }
        values = list(self.symbol_map.keys())
        self.ticker_combo["values"] = values
        if values and not self.ticker_var.get():
            self.ticker_var.set(values[0])

    def selected_ticker(self):
        label = self.ticker_var.get()
        return self.symbol_map.get(label, label.split(" — ")[0])

    @staticmethod
    def parse_float(text, field):
        try:
            return float(text.strip().replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{field}” musi być liczbą.") from exc

    def analyze(self):
        self.ensure_connection()
        try:
            shares = int(self.parse_float(self.shares_var.get(), "Liczba akcji"))
            cash = self.parse_float(self.cash_var.get(), "Gotówka")
            max_weight = self.parse_float(
                self.max_weight_var.get(),
                "Maksymalna waga",
            )
            event_days = int(
                self.parse_float(self.event_days_var.get(), "Bufor wydarzenia")
            )
            analysis = analyze_decision(
                self.connection,
                self.selected_ticker(),
                planned_shares=shares,
                available_cash=cash,
                max_position_pct=max_weight,
                event_buffer_days=event_days,
            )
        except Exception as exc:
            log_exception("Asystent decyzji", exc)
            messagebox.showerror(
                "Asystent decyzji",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.current_analysis = analysis
        self.show_analysis(analysis)

    def show_analysis(self, analysis):
        self.metrics["decision"].set(analysis["decision"])
        self.metrics["confidence"].set(f"{analysis['confidence']}%")
        self.metrics["combined"].set(
            f"{analysis['combined_score']:.0f}/100"
        )
        self.metrics["watch"].set(analysis["watch_signal"])
        self.metrics["weight"].set(
            f"{analysis['projected_weight_pct']:.2f}%"
        )
        self.metrics["cost"].set(
            f"{analysis['purchase_amount_pln']:,.2f} zł"
        )

        self.checks_tree.delete(*self.checks_tree.get_children())
        for check in analysis["checks"]:
            if check["status"] == "OK":
                tag = "ok"
            elif check["status"] in {"UWAGA", "CZEKAJ"}:
                tag = "warn"
            else:
                tag = "bad"
            self.checks_tree.insert(
                "",
                "end",
                tags=(tag,),
                values=(
                    check["area"],
                    check["status"],
                    check["details"],
                ),
            )

        self.report_text.delete("1.0", "end")
        self.report_text.insert(
            "end",
            f"{analysis['narrative']}\n\n"
            "CZYNNIKI POZYTYWNE:\n",
        )
        if analysis["positive_reasons"]:
            for reason in analysis["positive_reasons"]:
                self.report_text.insert("end", f"• {reason}\n")
        else:
            self.report_text.insert("end", "• Brak wyraźnych czynników pozytywnych.\n")

        self.report_text.insert("end", "\nRYZYKA I OGRANICZENIA:\n")
        if analysis["negative_reasons"]:
            for reason in analysis["negative_reasons"]:
                self.report_text.insert("end", f"• {reason}\n")
        else:
            self.report_text.insert("end", "• Brak istotnych blokad mechanicznych.\n")

        self.report_text.insert(
            "end",
            "\nUwaga: to mechaniczna analiza zgodności z ustawioną strategią, "
            "a nie rekomendacja inwestycyjna.\n",
        )

        details = [
            ("Kurs", f"{analysis['price']:.4f} {analysis['currency']}"),
            ("Kurs walutowy", f"{analysis['fx']:.4f}"),
            ("Obecne akcje", f"{analysis['current_shares']:.2f}"),
            ("Średnia cena", f"{analysis['current_avg_price']:.4f}"),
            ("Wartość pozycji", f"{analysis['current_value_pln']:,.2f} zł"),
            ("Wynik pozycji", f"{analysis['current_gain_pln']:+,.2f} zł"),
            ("Waga obecna", f"{analysis['current_weight_pct']:.2f}%"),
            ("Akcje planowane", str(analysis["planned_shares"])),
            ("Koszt", f"{analysis['purchase_amount_pln']:,.2f} zł"),
            ("Gotówka po zakupie", f"{analysis['cash_after_pln']:,.2f} zł"),
            ("Waga po zakupie", f"{analysis['projected_weight_pct']:.2f}%"),
            ("Nowa średnia", f"{analysis['projected_avg_price']:.4f}"),
            ("Technika", f"{analysis['technical_score']:.0f}/100"),
            ("Fundamenty", f"{analysis['fundamental_score']:.0f}/100"),
            ("Trend", analysis["trend"] or "—"),
            ("RSI", f"{analysis['rsi']:.1f}"),
            ("Wsparcie", f"{analysis['support']:.4f}"),
            ("Opór", f"{analysis['resistance']:.4f}"),
            ("C/Z", f"{analysis['pe']:.2f}" if analysis["pe"] else "—"),
            (
                "EV/EBITDA",
                f"{analysis['ev_ebitda']:.2f}" if analysis["ev_ebitda"] else "—",
            ),
            ("ROE", f"{analysis['roe']:.2f}%" if analysis["roe"] else "—"),
            (
                "Dywidenda",
                f"{analysis['dividend_yield']:.2f}%"
                if analysis["dividend_yield"] else "—",
            ),
        ]
        self.details_tree.delete(*self.details_tree.get_children())
        for field, value in details:
            self.details_tree.insert("", "end", values=(field, value))

    def save(self):
        self.ensure_connection()
        if not self.current_analysis:
            messagebox.showinfo(
                "Asystent decyzji",
                "Najpierw wykonaj analizę.",
            )
            return
        try:
            analysis_id = save_analysis(
                self.connection,
                self.current_analysis,
            )
            self.refresh_history()
            messagebox.showinfo(
                "Asystent decyzji",
                f"Analiza została zapisana pod numerem {analysis_id}.",
            )
        except Exception as exc:
            log_exception("Zapisywanie analizy decyzji", exc)
            messagebox.showerror(
                "Asystent decyzji",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )

    def refresh_history(self):
        self.ensure_connection()
        rows = analysis_history(self.connection)
        self.history_tree.delete(*self.history_tree.get_children())
        for row in rows:
            self.history_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["created_at"],
                    row["ticker"],
                    row["planned_shares"],
                    row["decision"],
                    f"{row['combined_score']:.0f}",
                    f"{row['projected_weight_pct']:.2f}",
                ),
            )

    def show_history_item(self):
        selected = self.history_tree.selection()
        if not selected:
            return
        row = self.connection.execute(
            "SELECT analysis_json FROM decision_analyses WHERE id=?",
            (int(selected[0]),),
        ).fetchone()
        if row is None:
            return
        try:
            analysis = json.loads(row["analysis_json"])
            self.current_analysis = analysis
            self.show_analysis(analysis)
        except Exception as exc:
            messagebox.showerror("Historia analiz", str(exc))

    def export_report(self):
        if not self.current_analysis:
            messagebox.showinfo(
                "Asystent decyzji",
                "Najpierw wykonaj analizę.",
            )
            return

        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = filedialog.asksaveasfilename(
            title="Zapisz raport decyzji",
            initialdir=str(REPORTS_DIR),
            initialfile=(
                f"decyzja_{self.current_analysis['ticker']}_"
                f"{self.current_analysis['created_at'][:10]}.txt"
            ),
            defaultextension=".txt",
            filetypes=[("Plik tekstowy", "*.txt")],
        )
        if not destination:
            return

        analysis = self.current_analysis
        lines = [
            f"INWESTOR 1.5 — RAPORT DECYZJI",
            f"Data: {analysis['created_at']}",
            f"Spółka: {analysis['name']} ({analysis['ticker']})",
            "",
            f"DECYZJA: {analysis['decision']}",
            f"Pewność reguł: {analysis['confidence']}%",
            f"Ocena łączna: {analysis['combined_score']:.0f}/100",
            f"Sygnał watchlisty: {analysis['watch_signal']}",
            "",
            analysis["narrative"],
            "",
            "Czynniki pozytywne:",
        ]
        lines.extend(f"- {item}" for item in analysis["positive_reasons"])
        lines.append("")
        lines.append("Ryzyka i ograniczenia:")
        lines.extend(f"- {item}" for item in analysis["negative_reasons"])
        lines.append("")
        lines.append("Kontrola warunków:")
        for check in analysis["checks"]:
            lines.append(
                f"- {check['area']}: {check['status']} — {check['details']}"
            )
        lines.extend(
            [
                "",
                "Scenariusz:",
                f"- Planowane akcje: {analysis['planned_shares']}",
                f"- Koszt: {analysis['purchase_amount_pln']:.2f} zł",
                f"- Gotówka po zakupie: {analysis['cash_after_pln']:.2f} zł",
                f"- Waga obecna: {analysis['current_weight_pct']:.2f}%",
                f"- Waga po zakupie: {analysis['projected_weight_pct']:.2f}%",
                f"- Nowa średnia: {analysis['projected_avg_price']:.4f} "
                f"{analysis['currency']}",
                "",
                "Raport ma charakter pomocniczy i nie jest rekomendacją inwestycyjną.",
            ]
        )

        Path(destination).write_text("\n".join(lines), encoding="utf-8")
        messagebox.showinfo(
            "Eksport",
            f"Raport zapisano w:\n{destination}",
        )
