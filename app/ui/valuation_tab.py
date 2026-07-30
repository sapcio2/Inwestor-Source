from __future__ import annotations

import json
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from matplotlib import dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app.database.db import connect, init_schema
from app.decision.valuation_engine import (
    save_valuation,
    valuation_history,
    value_company,
    value_portfolio,
)
from app.services.logging_service import LOG_PATH, log_exception



def _history_chart_points(rows):
    """Zwraca chronologiczne punkty historii wartości godziwej."""

    points = []

    for row in rows:
        created_at = str(row.get("created_at") or "").strip()

        try:
            timestamp = datetime.fromisoformat(created_at)
        except (TypeError, ValueError):
            continue

        try:
            fair_value = float(row.get("fair_value") or 0.0)
        except (TypeError, ValueError):
            continue

        if fair_value <= 0:
            continue

        points.append((timestamp, fair_value))

    points.sort(key=lambda point: point[0])
    return points



def _history_chart_snapshot_rows(rows):
    """Normalizuje i porządkuje snapshoty używane przez wykres."""

    snapshots = []

    for row in rows:
        created_at = str(row.get("created_at") or "").strip()

        try:
            timestamp = datetime.fromisoformat(created_at)
        except (TypeError, ValueError):
            continue

        try:
            fair_value = float(row.get("fair_value") or 0.0)
        except (TypeError, ValueError):
            fair_value = 0.0

        try:
            market_price = float(row.get("current_price") or 0.0)
        except (TypeError, ValueError):
            market_price = 0.0

        if fair_value <= 0 and market_price <= 0:
            continue

        snapshot = dict(row)
        snapshot["_chart_timestamp"] = timestamp
        snapshot["_chart_fair_value"] = fair_value if fair_value > 0 else None
        snapshot["_chart_market_price"] = (
            market_price if market_price > 0 else None
        )
        snapshots.append(snapshot)

    snapshots.sort(key=lambda item: item["_chart_timestamp"])
    return snapshots


def _history_chart_series(rows):
    """Zwraca chronologiczne serie Fair Value i kursu rynkowego."""

    return [
        (
            snapshot["_chart_timestamp"],
            snapshot["_chart_fair_value"],
            snapshot["_chart_market_price"],
        )
        for snapshot in _history_chart_snapshot_rows(rows)
    ]


def _history_snapshot_details(row):
    """Buduje czytelny opis pojedynczego snapshotu wyceny."""

    created_at = str(row.get("created_at") or "").strip()
    try:
        timestamp = datetime.fromisoformat(created_at)
        date_text = timestamp.strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        date_text = created_at or "—"

    def format_number(value, digits=2):
        try:
            number = float(value)
        except (TypeError, ValueError):
            return "—"
        return f"{number:.{digits}f}"

    fair_value = format_number(row.get("fair_value"))
    market_price = format_number(row.get("current_price"))
    margin = format_number(row.get("margin_of_safety_pct"))
    confidence = format_number(row.get("confidence"), digits=0)
    source = str(row.get("source") or "VALUATION_ENGINE").strip()
    source = source or "VALUATION_ENGINE"

    return (
        f"Data: {date_text}   |   "
        f"Fair Value: {fair_value}   |   "
        f"Market Price: {market_price}   |   "
        f"Margin of Safety: {margin}%   |   "
        f"Źródło: {source}   |   "
        f"Pewność: {confidence}%"
    )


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
        lower.add(history_frame, weight=3)

        history_pane = ttk.Panedwindow(
            history_frame,
            orient="vertical",
        )
        history_pane.pack(fill="both", expand=True)

        history_table_frame = ttk.Frame(history_pane)
        history_pane.add(history_table_frame, weight=2)

        self.history_tree = ttk.Treeview(
            history_table_frame,
            columns=("date", "ticker", "price", "fair", "margin", "confidence"),
            show="headings",
            height=6,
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

        history_scroll = ttk.Scrollbar(
            history_table_frame,
            orient="vertical",
            command=self.history_tree.yview,
        )
        self.history_tree.configure(
            yscrollcommand=history_scroll.set,
        )
        self.history_tree.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        history_scroll.grid(
            row=0,
            column=1,
            sticky="ns",
        )
        history_table_frame.rowconfigure(0, weight=1)
        history_table_frame.columnconfigure(0, weight=1)

        chart_frame = ttk.LabelFrame(
            history_pane,
            text="Historia wartości godziwej",
            padding=4,
        )
        history_pane.add(chart_frame, weight=3)

        self.history_figure = Figure(
            figsize=(5.2, 2.7),
            dpi=100,
        )
        self.history_canvas = FigureCanvasTkAgg(
            self.history_figure,
            master=chart_frame,
        )
        self.history_canvas.get_tk_widget().pack(
            fill="both",
            expand=True,
        )
        self.history_snapshot_var = tk.StringVar(
            value="Kliknij punkt na wykresie, aby zobaczyć szczegóły snapshotu."
        )
        ttk.Label(
            chart_frame,
            textvariable=self.history_snapshot_var,
            anchor="w",
            justify="left",
            wraplength=760,
        ).pack(
            fill="x",
            padx=6,
            pady=(3, 2),
        )
        self.history_canvas.mpl_connect(
            "pick_event",
            self._on_history_point_pick,
        )
        self._draw_empty_history_chart(
            "Wybierz spółkę, aby wyświetlić wykres."
        )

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
        self.refresh_history_chart(row["ticker"])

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

    def _draw_empty_history_chart(self, message):
        self.history_figure.clear()
        axis = self.history_figure.add_subplot(111)
        axis.text(
            0.5,
            0.5,
            message,
            ha="center",
            va="center",
            transform=axis.transAxes,
            wrap=True,
        )
        axis.set_axis_off()
        self.history_figure.tight_layout()
        self.history_canvas.draw_idle()

    def _show_history_snapshot(self, snapshot):
        self.history_snapshot_var.set(
            _history_snapshot_details(snapshot)
        )

    def _on_history_point_pick(self, event):
        snapshots = getattr(
            event.artist,
            "_valuation_snapshots",
            None,
        )
        indices = list(getattr(event, "ind", ()) or ())

        if not snapshots or not indices:
            return

        index = int(indices[0])
        if index < 0 or index >= len(snapshots):
            return

        self._show_history_snapshot(snapshots[index])

    def refresh_history_chart(self, ticker):
        normalized_ticker = str(ticker or "").strip().upper()

        if not normalized_ticker:
            self._draw_empty_history_chart(
                "Wybierz spółkę, aby wyświetlić wykres."
            )
            return

        rows = valuation_history(
            self.connection,
            ticker=normalized_ticker,
            limit=500,
        )
        snapshots = _history_chart_snapshot_rows(rows)
        series = [
            (
                snapshot["_chart_timestamp"],
                snapshot["_chart_fair_value"],
                snapshot["_chart_market_price"],
            )
            for snapshot in snapshots
        ]

        self.history_snapshot_var.set(
            "Kliknij punkt na wykresie, aby zobaczyć szczegóły snapshotu."
        )

        if not series:
            self._draw_empty_history_chart(
                f"Brak zapisanej historii wyceny dla {normalized_ticker}."
            )
            return

        dates = [point[0] for point in series]
        fair_values = [point[1] for point in series]
        market_prices = [point[2] for point in series]

        self.history_figure.clear()
        axis = self.history_figure.add_subplot(111)

        if any(value is not None for value in fair_values):
            fair_line, = axis.plot(
                dates,
                fair_values,
                marker="o",
                linewidth=1.8,
                label="Fair Value",
                picker=6,
            )
            fair_line._valuation_snapshots = snapshots

        if any(value is not None for value in market_prices):
            market_line, = axis.plot(
                dates,
                market_prices,
                marker="o",
                linewidth=1.5,
                linestyle="--",
                label="Market Price",
                picker=6,
            )
            market_line._valuation_snapshots = snapshots

        axis.set_title(
            f"{normalized_ticker} — Fair Value vs Market Price"
        )
        axis.set_ylabel("Wartość / kurs")
        axis.grid(True, alpha=0.3)
        axis.margins(x=0.04, y=0.12)
        axis.relim()
        axis.autoscale_view()
        axis.xaxis.set_major_locator(
            mdates.AutoDateLocator(minticks=3, maxticks=7)
        )
        axis.xaxis.set_major_formatter(
            mdates.ConciseDateFormatter(axis.xaxis.get_major_locator())
        )
        axis.legend(loc="best")
        self.history_figure.tight_layout()
        self.history_canvas.draw_idle()

    def refresh_history(self):
        self.history_tree.delete(
            *self.history_tree.get_children()
        )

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

        if self.current_valuation:
            self.refresh_history_chart(
                self.current_valuation["ticker"]
            )
        else:
            self._draw_empty_history_chart(
                "Wybierz spółkę, aby wyświetlić wykres."
            )
