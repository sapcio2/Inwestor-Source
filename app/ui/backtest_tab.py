from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.config import REPORTS_DIR
from app.database.db import connect, init_schema
from app.services.backtest import (
    available_tickers,
    backtest_history,
    run_backtest,
    save_backtest,
)
from app.services.logging_service import LOG_PATH, log_exception


class BacktestTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self.current_result = None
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
        controls = ttk.LabelFrame(self, text="Parametry backtestu", padding=8)
        controls.pack(fill="x", pady=(0, 8))

        ttk.Label(controls, text="Spółka").grid(row=0, column=0, padx=4, pady=4)
        self.ticker_var = tk.StringVar()
        self.ticker_combo = ttk.Combobox(
            controls, textvariable=self.ticker_var, state="readonly", width=30
        )
        self.ticker_combo.grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(controls, text="Strategia").grid(row=0, column=2, padx=4, pady=4)
        self.strategy_var = tk.StringVar(value="EMA20/50 + RSI")
        ttk.Combobox(
            controls,
            textvariable=self.strategy_var,
            state="readonly",
            values=[
                "EMA20/50 + RSI",
                "MACD + EMA200",
                "RSI wyprzedanie",
                "Trend EMA20/50/200",
            ],
            width=22,
        ).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(controls, text="Okres").grid(row=0, column=4, padx=4, pady=4)
        self.period_var = tk.StringVar(value="5y")
        ttk.Combobox(
            controls,
            textvariable=self.period_var,
            state="readonly",
            values=["1y", "2y", "5y", "10y", "max"],
            width=8,
        ).grid(row=0, column=5, padx=4, pady=4)

        fields = [
            ("capital", "Kapitał PLN", "10000"),
            ("position", "Wielkość pozycji %", "100"),
            ("stop", "Stop loss %", "10"),
            ("take", "Take profit %", "25"),
            ("commission", "Prowizja %", "0.2"),
        ]
        self.vars = {}
        for index, (key, label, default) in enumerate(fields):
            ttk.Label(controls, text=label).grid(
                row=1, column=index * 2, padx=4, pady=4
            )
            var = tk.StringVar(value=default)
            ttk.Entry(controls, textvariable=var, width=10).grid(
                row=1, column=index * 2 + 1, padx=4, pady=4
            )
            self.vars[key] = var

        ttk.Button(
            controls, text="Uruchom backtest", command=self.run
        ).grid(row=0, column=6, padx=8)
        ttk.Button(
            controls, text="Zapisz wynik", command=self.save
        ).grid(row=0, column=7, padx=4)
        ttk.Button(
            controls, text="Eksport raportu", command=self.export
        ).grid(row=0, column=8, padx=4)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        specs = [
            ("return", "Zwrot strategii"),
            ("buyhold", "Kup i trzymaj"),
            ("excess", "Nadwyżka"),
            ("trades", "Transakcje"),
            ("winrate", "Skuteczność"),
            ("drawdown", "Max obsunięcie"),
            ("sharpe", "Sharpe"),
        ]
        for i, (key, label) in enumerate(specs):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=i, sticky="nsew", padx=3)
            metrics.columnconfigure(i, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, font=("Sans", 11, "bold")).pack()
            self.metrics[key] = var

        panes = ttk.Panedwindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True)

        left = ttk.Frame(panes)
        panes.add(left, weight=3)
        self.figure = Figure(figsize=(8, 6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=left)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        right = ttk.Frame(panes)
        panes.add(right, weight=2)

        ttk.Label(right, text="Transakcje", font=("Sans", 11, "bold")).pack(anchor="w")
        self.trades_tree = ttk.Treeview(
            right,
            columns=("entry", "exit", "entry_price", "exit_price", "shares", "return", "profit", "days", "reason"),
            show="headings",
            height=18,
        )
        for col, heading, width in [
            ("entry", "Wejście", 85),
            ("exit", "Wyjście", 85),
            ("entry_price", "Cena wejścia", 85),
            ("exit_price", "Cena wyjścia", 85),
            ("shares", "Akcje", 60),
            ("return", "Zwrot %", 70),
            ("profit", "Wynik", 85),
            ("days", "Dni", 55),
            ("reason", "Powód", 120),
        ]:
            self.trades_tree.heading(col, text=heading)
            self.trades_tree.column(col, width=width, anchor="center")
        self.trades_tree.pack(fill="both", expand=True, pady=4)

        ttk.Label(self, text="Historia backtestów", font=("Sans", 11, "bold")).pack(anchor="w", pady=(8, 0))
        self.history_tree = ttk.Treeview(
            self,
            columns=("date", "ticker", "strategy", "period", "return", "buyhold", "trades", "winrate", "drawdown"),
            show="headings",
            height=6,
        )
        for col, heading, width in [
            ("date", "Data", 145),
            ("ticker", "Ticker", 70),
            ("strategy", "Strategia", 180),
            ("period", "Okres", 60),
            ("return", "Zwrot %", 80),
            ("buyhold", "Kup/trzymaj %", 90),
            ("trades", "Trans.", 60),
            ("winrate", "Skuteczność %", 90),
            ("drawdown", "Obsunięcie %", 90),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="x", pady=4)
        self.history_tree.bind("<Double-1>", lambda event: self.load_history())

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
    def parse(text, label):
        try:
            return float(text.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{label}” musi być liczbą.") from exc

    def run(self):
        self.ensure_connection()
        try:
            result = run_backtest(
                self.connection,
                ticker=self.selected_ticker(),
                strategy=self.strategy_var.get(),
                period=self.period_var.get(),
                initial_capital=self.parse(self.vars["capital"].get(), "Kapitał"),
                position_size_pct=self.parse(self.vars["position"].get(), "Wielkość pozycji"),
                stop_loss_pct=self.parse(self.vars["stop"].get(), "Stop loss"),
                take_profit_pct=self.parse(self.vars["take"].get(), "Take profit"),
                commission_pct=self.parse(self.vars["commission"].get(), "Prowizja"),
            )
        except Exception as exc:
            log_exception("Backtest", exc)
            messagebox.showerror(
                "Backtest",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.current_result = result
        self.show_result(result)

    def show_result(self, result):
        self.metrics["return"].set(f"{result['total_return_pct']:+.2f}%")
        self.metrics["buyhold"].set(f"{result['buy_hold_pct']:+.2f}%")
        self.metrics["excess"].set(f"{result['excess_return_pct']:+.2f}%")
        self.metrics["trades"].set(str(result["trade_count"]))
        self.metrics["winrate"].set(f"{result['win_rate_pct']:.1f}%")
        self.metrics["drawdown"].set(f"{result['max_drawdown_pct']:.1f}%")
        self.metrics["sharpe"].set(f"{result['sharpe_ratio']:.2f}")

        self.trades_tree.delete(*self.trades_tree.get_children())
        for trade in result["trades"]:
            self.trades_tree.insert(
                "",
                "end",
                values=(
                    trade["entry_date"],
                    trade["exit_date"],
                    f"{trade['entry_price']:.4f}",
                    f"{trade['exit_price']:.4f}",
                    trade["shares"],
                    f"{trade['return_pct']:+.2f}",
                    f"{trade['profit']:+.2f}",
                    trade["holding_days"],
                    trade["reason"],
                ),
            )

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        dates = [item["date"] for item in result["equity_curve"]]
        values = [item["value"] for item in result["equity_curve"]]
        ax.plot(dates, values, label="Kapitał strategii")
        ax.set_title(
            f"{result['name']} — {result['strategy']} ({result['period']})"
        )
        ax.set_ylabel("Wartość portfela")
        ax.grid(True)
        ax.legend()
        if len(dates) > 12:
            step = max(1, len(dates) // 10)
            ax.set_xticks(range(0, len(dates), step))
            ax.set_xticklabels(
                [dates[i] for i in range(0, len(dates), step)],
                rotation=35,
                ha="right",
            )
        self.figure.tight_layout()
        self.canvas.draw()

    def save(self):
        if not self.current_result:
            messagebox.showinfo("Backtest", "Najpierw uruchom backtest.")
            return
        try:
            result_id = save_backtest(self.connection, self.current_result)
            self.refresh_history()
            messagebox.showinfo(
                "Backtest", f"Zapisano wynik nr {result_id}."
            )
        except Exception as exc:
            log_exception("Zapis backtestu", exc)
            messagebox.showerror("Backtest", str(exc))

    def refresh_history(self):
        self.ensure_connection()
        self.history_tree.delete(*self.history_tree.get_children())
        for row in backtest_history(self.connection):
            self.history_tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                values=(
                    row["created_at"],
                    row["ticker"],
                    row["strategy"],
                    row["period"],
                    f"{row['total_return_pct']:+.2f}",
                    f"{row['buy_hold_pct']:+.2f}",
                    row["trade_count"],
                    f"{row['win_rate_pct']:.1f}",
                    f"{row['max_drawdown_pct']:.1f}",
                ),
            )

    def load_history(self):
        selected = self.history_tree.selection()
        if not selected:
            return
        row = self.connection.execute(
            "SELECT result_json FROM backtest_runs WHERE id=?",
            (int(selected[0]),),
        ).fetchone()
        if row:
            result = json.loads(row["result_json"])
            self.current_result = result
            self.show_result(result)

    def export(self):
        if not self.current_result:
            messagebox.showinfo("Backtest", "Najpierw uruchom backtest.")
            return
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = filedialog.asksaveasfilename(
            title="Eksport backtestu",
            initialdir=str(REPORTS_DIR),
            initialfile=f"backtest_{self.current_result['ticker']}.txt",
            defaultextension=".txt",
            filetypes=[("Plik tekstowy", "*.txt")],
        )
        if not destination:
            return

        result = self.current_result
        lines = [
            "INWESTOR 1.7 — RAPORT BACKTESTU",
            f"Data: {result['created_at']}",
            f"Spółka: {result['name']} ({result['ticker']})",
            f"Strategia: {result['strategy']}",
            f"Okres: {result['period']}",
            "",
            f"Kapitał początkowy: {result['initial_capital']:.2f}",
            f"Wartość końcowa: {result['final_value']:.2f}",
            f"Zwrot strategii: {result['total_return_pct']:+.2f}%",
            f"Kup i trzymaj: {result['buy_hold_pct']:+.2f}%",
            f"Nadwyżka: {result['excess_return_pct']:+.2f}%",
            f"Liczba transakcji: {result['trade_count']}",
            f"Skuteczność: {result['win_rate_pct']:.2f}%",
            f"Średnia transakcja: {result['average_trade_pct']:+.2f}%",
            f"Max obsunięcie: {result['max_drawdown_pct']:.2f}%",
            f"Sharpe: {result['sharpe_ratio']:.2f}",
            f"Ekspozycja: {result['exposure_pct']:.2f}%",
            f"Prowizje: {result['total_commission']:.2f}",
            "",
            "TRANSAKCJE:",
        ]
        for trade in result["trades"]:
            lines.append(
                f"- {trade['entry_date']} → {trade['exit_date']}: "
                f"{trade['return_pct']:+.2f}%, "
                f"wynik {trade['profit']:+.2f}, "
                f"{trade['reason']}"
            )
        lines.append("")
        lines.append(
            "Wynik historyczny nie gwarantuje podobnych rezultatów w przyszłości."
        )
        Path(destination).write_text("\n".join(lines), encoding="utf-8")
        messagebox.showinfo("Eksport", f"Zapisano:\n{destination}")
