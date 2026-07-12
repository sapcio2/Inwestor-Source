from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.database.db import connect, init_schema
from app.services.logging_service import LOG_PATH, log_exception
from app.services.performance import (
    BENCHMARKS,
    benchmark_frame,
    benchmark_returns,
    current_portfolio_snapshot,
    decision_statistics,
    download_benchmark,
    normalized_comparison,
    performance_metrics,
    save_benchmark_series,
    save_daily_snapshot,
    snapshot_frame,
)


class PerformanceTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.portfolio_frame = None
        self.comparison = None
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
            text="Wyniki portfela i benchmarki 3.3",
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Button(
            header,
            text="Zapisz dzisiejszy stan",
            command=self.save_snapshot,
            style="Accent.TButton",
        ).pack(side="right", padx=3)
        ttk.Button(
            header,
            text="Pobierz benchmarki",
            command=self.update_benchmarks,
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
            ("value", "Wartość"),
            ("xirr", "XIRR"),
            ("cagr", "CAGR"),
            ("drawdown", "Max obsunięcie"),
            ("sharpe", "Sharpe"),
            ("sortino", "Sortino"),
            ("snapshots", "Dni historii"),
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

        self.chart_page = ttk.Frame(self.notebook, padding=8)
        self.monthly_page = ttk.Frame(self.notebook, padding=8)
        self.benchmark_page = ttk.Frame(self.notebook, padding=8)
        self.decisions_page = ttk.Frame(self.notebook, padding=8)

        self.notebook.add(self.chart_page, text="Wykres wyników")
        self.notebook.add(self.monthly_page, text="Wyniki miesięczne")
        self.notebook.add(self.benchmark_page, text="Benchmarki")
        self.notebook.add(self.decisions_page, text="Skuteczność decyzji")

        self.figure = Figure(figsize=(10, 6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.chart_page)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        self.monthly_tree = ttk.Treeview(
            self.monthly_page,
            columns=("month", "return"),
            show="headings",
        )
        self.monthly_tree.heading("month", text="Miesiąc")
        self.monthly_tree.heading("return", text="Zwrot %")
        self.monthly_tree.column("month", width=140, anchor="center")
        self.monthly_tree.column("return", width=140, anchor="center")
        self.monthly_tree.pack(fill="both", expand=True)

        benchmark_top = ttk.Frame(self.benchmark_page)
        benchmark_top.pack(fill="x")
        ttk.Label(
            benchmark_top,
            text=(
                "Benchmarki są porównywane od pierwszej zapisanej migawki "
                "portfela. Wartość początkowa = 100."
            ),
            style="Muted.TLabel",
        ).pack(side="left")

        self.benchmark_tree = ttk.Treeview(
            self.benchmark_page,
            columns=("name", "return", "difference"),
            show="headings",
        )
        self.benchmark_tree.heading("name", text="Benchmark")
        self.benchmark_tree.heading("return", text="Zwrot %")
        self.benchmark_tree.heading("difference", text="Różnica do portfela pp.")
        self.benchmark_tree.column("name", width=160, anchor="center")
        self.benchmark_tree.column("return", width=140, anchor="center")
        self.benchmark_tree.column("difference", width=190, anchor="center")
        self.benchmark_tree.pack(fill="both", expand=True, pady=6)

        decision_metrics = ttk.Frame(self.decisions_page)
        decision_metrics.pack(fill="x", pady=(0, 6))
        self.decision_vars = {}
        for index, (key, label) in enumerate([
            ("count", "Ocenione decyzje"),
            ("average", "Średni wynik"),
            ("seven", "Skuteczność 7+ dni"),
            ("thirty", "Skuteczność 30+ dni"),
            ("ninety", "Skuteczność 90+ dni"),
        ]):
            box = ttk.LabelFrame(decision_metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=3)
            decision_metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, style="Metric.TLabel").pack()
            self.decision_vars[key] = var

        self.decisions_tree = ttk.Treeview(
            self.decisions_page,
            columns=("ticker", "action", "age", "result", "score", "confidence"),
            show="headings",
        )
        for col, heading, width in [
            ("ticker", "Ticker", 90),
            ("action", "Działanie", 100),
            ("age", "Wiek dni", 85),
            ("result", "Wynik %", 100),
            ("score", "Ocena silnika", 110),
            ("confidence", "Pewność", 95),
        ]:
            self.decisions_tree.heading(col, text=heading)
            self.decisions_tree.column(col, width=width, anchor="center")
        self.decisions_tree.pack(fill="both", expand=True)

    @staticmethod
    def metric(value, suffix="", digits=2):
        if value is None:
            return "za mało danych"
        return f"{value:+.{digits}f}{suffix}"

    def save_snapshot(self):
        self.ensure_connection()
        try:
            save_daily_snapshot(self.connection)
            self.refresh()
            messagebox.showinfo(
                "Wyniki portfela",
                "Dzisiejszy stan portfela został zapisany.",
            )
        except Exception as exc:
            log_exception("Zapis migawki portfela", exc)
            messagebox.showerror("Wyniki portfela", str(exc))

    def update_benchmarks(self):
        self.ensure_connection()
        frame = snapshot_frame(self.connection)
        if frame.empty:
            messagebox.showinfo(
                "Benchmarki",
                "Najpierw zapisz co najmniej jedną migawkę portfela.",
            )
            return

        start_date = frame.index[0].date().isoformat()
        errors = []
        total = 0
        for name in BENCHMARKS:
            try:
                series = download_benchmark(name, start_date)
                total += save_benchmark_series(self.connection, name, series)
            except Exception as exc:
                errors.append(f"{name}: {exc}")
                log_exception(f"Benchmark {name}", exc)

        self.refresh()
        if errors:
            messagebox.showwarning(
                "Benchmarki",
                f"Zapisano {total} obserwacji.\n\n"
                + "\n".join(errors),
            )
        else:
            messagebox.showinfo(
                "Benchmarki",
                f"Zapisano {total} obserwacji benchmarków.",
            )

    def refresh(self):
        self.ensure_connection()
        try:
            # Current day is refreshed automatically without duplicating dates.
            save_daily_snapshot(self.connection)
            frame = snapshot_frame(self.connection)
            metrics = performance_metrics(self.connection, frame)
        except Exception as exc:
            log_exception("Wyniki portfela 3.3", exc)
            messagebox.showerror(
                "Wyniki portfela",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.portfolio_frame = frame
        self.metrics["value"].set(f"{metrics['current_value']:,.2f} zł")
        self.metrics["xirr"].set(self.metric(metrics["xirr_pct"], "%"))
        self.metrics["cagr"].set(self.metric(metrics["cagr_pct"], "%"))
        self.metrics["drawdown"].set(
            self.metric(metrics["max_drawdown_pct"], "%")
        )
        self.metrics["sharpe"].set(self.metric(metrics["sharpe"], "", 2))
        self.metrics["sortino"].set(self.metric(metrics["sortino"], "", 2))
        self.metrics["snapshots"].set(str(metrics["snapshot_count"]))

        self.monthly_tree.delete(*self.monthly_tree.get_children())
        for row in reversed(metrics["monthly_returns"]):
            self.monthly_tree.insert(
                "",
                "end",
                values=(row["month"], f"{row['return_pct']:+.2f}"),
            )

        benchmarks = {
            name: benchmark_frame(self.connection, name)
            for name in BENCHMARKS
        }
        self.comparison = normalized_comparison(frame, benchmarks)
        self._draw_chart()
        self._refresh_benchmarks()
        self._refresh_decisions()

    def _draw_chart(self):
        self.figure.clear()
        ax = self.figure.add_subplot(111)

        if self.comparison is None or self.comparison.empty:
            ax.text(
                0.5,
                0.5,
                "Zapisuj stan portfela przez kolejne dni,\n"
                "aby zbudować historię wyników.",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
            ax.set_axis_off()
        else:
            for column in self.comparison.columns:
                ax.plot(
                    self.comparison.index,
                    self.comparison[column],
                    label=column,
                )
            ax.axhline(100, linewidth=0.8)
            ax.set_title("Portfel i benchmarki — wartość początkowa 100")
            ax.set_ylabel("Wartość znormalizowana")
            ax.grid(True)
            ax.legend()
            self.figure.autofmt_xdate()

        self.figure.tight_layout()
        self.canvas.draw()

    def _refresh_benchmarks(self):
        self.benchmark_tree.delete(*self.benchmark_tree.get_children())
        returns = benchmark_returns(self.comparison)
        portfolio_return = next(
            (
                row["return_pct"]
                for row in returns
                if row["name"] == "Portfel"
            ),
            0.0,
        )
        for row in returns:
            difference = row["return_pct"] - portfolio_return
            self.benchmark_tree.insert(
                "",
                "end",
                values=(
                    row["name"],
                    f"{row['return_pct']:+.2f}",
                    "—" if row["name"] == "Portfel" else f"{difference:+.2f}",
                ),
            )

    def _refresh_decisions(self):
        stats = decision_statistics(self.connection)
        self.decision_vars["count"].set(str(stats["count"]))
        self.decision_vars["average"].set(
            f"{stats['average_return']:+.2f}%"
        )
        self.decision_vars["seven"].set(
            f"{stats['after_7']['success_rate']:.1f}%"
        )
        self.decision_vars["thirty"].set(
            f"{stats['after_30']['success_rate']:.1f}%"
        )
        self.decision_vars["ninety"].set(
            f"{stats['after_90']['success_rate']:.1f}%"
        )

        self.decisions_tree.delete(*self.decisions_tree.get_children())
        for row in sorted(
            stats["rows"],
            key=lambda item: item["return_pct"],
            reverse=True,
        ):
            self.decisions_tree.insert(
                "",
                "end",
                values=(
                    row["ticker"],
                    row["action"],
                    row["age_days"],
                    f"{row['return_pct']:+.2f}",
                    row["score"],
                    f"{row['confidence']}%",
                ),
            )
