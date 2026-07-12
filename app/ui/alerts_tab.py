from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.database.db import connect, init_schema
from app.services.logging_service import log_exception, LOG_PATH
from app.services.alerts import (
    acknowledge_alert,
    alert_history,
    close_alert,
    generate_alerts,
    get_settings,
    list_alerts,
    update_setting,
)


class AlertSettingsDialog(tk.Toplevel):
    FIELDS = [
        ("combined_score_min", "Minimalny ranking łączny"),
        ("near_buy_pct", "Blisko zakupu — % nad Kup 1"),
        ("event_days", "Kalendarz — liczba dni"),
        ("max_position_pct", "Maksymalna waga pozycji %"),
        ("volume_ratio_min", "Minimalny relatywny wolumen"),
    ]

    def __init__(self, parent, connection):
        super().__init__(parent)
        self.connection = connection
        self.result = False
        self.title("Ustawienia alertów")
        self.resizable(False, False)

        settings = get_settings(connection)
        self.entries = {}

        for index, (key, label) in enumerate(self.FIELDS):
            ttk.Label(self, text=label).grid(
                row=index,
                column=0,
                sticky="w",
                padx=8,
                pady=5,
            )
            entry = ttk.Entry(self, width=18)
            entry.grid(row=index, column=1, padx=8, pady=5)
            entry.insert(0, str(settings[key]))
            self.entries[key] = entry

        self.ema_var = tk.BooleanVar(
            value=bool(settings.get("ema200_alert", 1))
        )
        ttk.Checkbutton(
            self,
            text="Alert, gdy kurs spada poniżej EMA200",
            variable=self.ema_var,
        ).grid(
            row=len(self.FIELDS),
            column=0,
            columnspan=2,
            sticky="w",
            padx=8,
            pady=5,
        )

        buttons = ttk.Frame(self)
        buttons.grid(
            row=len(self.FIELDS) + 1,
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

    def save(self):
        try:
            values = {
                key: float(entry.get().replace(",", "."))
                for key, entry in self.entries.items()
            }
        except ValueError:
            messagebox.showerror(
                "Alerty",
                "Wszystkie wartości muszą być liczbami.",
                parent=self,
            )
            return

        if not 0 <= values["combined_score_min"] <= 100:
            messagebox.showerror(
                "Alerty",
                "Minimalny ranking musi być w zakresie 0–100.",
                parent=self,
            )
            return

        for key, value in values.items():
            update_setting(self.connection, key, value)
        update_setting(
            self.connection,
            "ema200_alert",
            1.0 if self.ema_var.get() else 0.0,
        )
        self.result = True
        self.destroy()


class AlertsTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self._build()
        self.refresh()

    def _build(self):
        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Button(
            toolbar,
            text="Przelicz alerty",
            command=self.recalculate,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Potwierdź",
            command=self.acknowledge,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Zamknij",
            command=self.close_selected,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Historia",
            command=self.show_history,
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar,
            text="Ustawienia",
            command=self.settings,
        ).pack(side="left", padx=12)

        self.status_var = tk.StringVar(value="Gotowy")
        ttk.Label(toolbar, textvariable=self.status_var).pack(
            side="left",
            padx=15,
        )

        filters = ttk.LabelFrame(self, text="Filtry", padding=8)
        filters.pack(fill="x", pady=(0, 8))

        ttk.Label(filters, text="Status").grid(row=0, column=0, padx=4)
        self.status_filter = tk.StringVar(value="AKTYWNE")
        ttk.Combobox(
            filters,
            textvariable=self.status_filter,
            state="readonly",
            values=[
                "AKTYWNE",
                "WSZYSTKIE",
                "NOWY",
                "POTWIERDZONY",
                "ZAMKNIĘTY",
            ],
            width=15,
        ).grid(row=0, column=1, padx=4)

        ttk.Label(filters, text="Kategoria").grid(row=0, column=2, padx=4)
        self.category_filter = tk.StringVar(value="WSZYSTKIE")
        ttk.Combobox(
            filters,
            textvariable=self.category_filter,
            state="readonly",
            values=[
                "WSZYSTKIE",
                "ZAKUP",
                "SPRZEDAŻ",
                "RYZYKO",
                "RANKING",
                "TECHNIKA",
                "KALENDARZ",
                "DANE",
            ],
            width=15,
        ).grid(row=0, column=3, padx=4)

        ttk.Label(filters, text="Maks. priorytet").grid(
            row=0,
            column=4,
            padx=4,
        )
        self.priority_filter = tk.StringVar(value="5")
        ttk.Combobox(
            filters,
            textvariable=self.priority_filter,
            state="readonly",
            values=["1", "2", "3", "4", "5"],
            width=6,
        ).grid(row=0, column=5, padx=4)

        ttk.Label(filters, text="Szukaj").grid(row=0, column=6, padx=4)
        self.search_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.search_var, width=18).grid(
            row=0,
            column=7,
            padx=4,
        )

        ttk.Button(
            filters,
            text="Zastosuj",
            command=self.refresh,
        ).grid(row=0, column=8, padx=8)

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for index, (key, label) in enumerate(
            [
                ("active", "Aktywne"),
                ("critical", "Priorytet 1"),
                ("buy", "Zakup"),
                ("risk", "Ryzyko"),
                ("calendar", "Kalendarz"),
            ]
        ):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=index, sticky="nsew", padx=4)
            metrics.columnconfigure(index, weight=1)
            var = tk.StringVar(value="0")
            ttk.Label(box, textvariable=var, font=("Sans", 13, "bold")).pack()
            self.metrics[key] = var

        columns = (
            "priority",
            "status",
            "ticker",
            "company",
            "category",
            "title",
            "reason",
            "current",
            "threshold",
            "event_date",
            "first_seen",
            "last_seen",
            "source",
        )
        headings = (
            "Priorytet",
            "Status",
            "Ticker",
            "Spółka",
            "Kategoria",
            "Alert",
            "Powód",
            "Wartość",
            "Próg",
            "Data wydarzenia",
            "Pierwszy raz",
            "Ostatnio",
            "Źródło",
        )
        widths = (
            70, 105, 75, 145, 90, 145, 430, 90, 90, 105, 140, 140, 110,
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

        self.tree.tag_configure("p1", background="#f4cccc")
        self.tree.tag_configure("p2", background="#fce5cd")
        self.tree.tag_configure("p3", background="#fff2cc")
        self.tree.tag_configure("ack", background="#d9ead3")
        self.tree.tag_configure("closed", background="#eeeeee")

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

        self.tree.bind("<Double-1>", lambda event: self.show_history())

    def ensure_connection(self):
        try:
            self.connection.execute("SELECT 1").fetchone()
        except Exception:
            try:
                self.connection = connect()
                init_schema(self.connection)
            except Exception as exc:
                log_exception("Ponowne połączenie Centrum alertów", exc)
                raise

    def selected_alert(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo(
                "Alerty",
                "Najpierw wybierz alert.",
            )
            return None
        return int(selected[0])

    def recalculate(self):
        self.ensure_connection()
        try:
            result = generate_alerts(self.connection)
            self.status_var.set(
                f"Aktywne alerty: {result['active_count']}"
            )
            self.refresh()
        except Exception as exc:
            log_exception("Przeliczanie alertów", exc)
            messagebox.showerror(
                "Alerty",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )

    def acknowledge(self):
        self.ensure_connection()
        alert_id = self.selected_alert()
        if alert_id is None:
            return
        acknowledge_alert(self.connection, alert_id)
        self.refresh()

    def close_selected(self):
        self.ensure_connection()
        alert_id = self.selected_alert()
        if alert_id is None:
            return
        close_alert(self.connection, alert_id)
        self.refresh()

    def settings(self):
        self.ensure_connection()
        dialog = AlertSettingsDialog(self, self.connection)
        self.wait_window(dialog)
        if dialog.result:
            self.recalculate()

    def show_history(self):
        self.ensure_connection()
        alert_id = self.selected_alert()
        if alert_id is None:
            return

        row = self.connection.execute(
            "SELECT alert_key,title,ticker FROM alerts WHERE id=?",
            (alert_id,),
        ).fetchone()
        if row is None:
            return

        history = alert_history(self.connection, row["alert_key"])

        window = tk.Toplevel(self)
        window.title(f"Historia alertu — {row['ticker']} {row['title']}")
        window.geometry("850x420")

        tree = ttk.Treeview(
            window,
            columns=("time", "type", "details"),
            show="headings",
        )
        tree.heading("time", text="Czas")
        tree.heading("type", text="Zdarzenie")
        tree.heading("details", text="Szczegóły")
        tree.column("time", width=160)
        tree.column("type", width=190)
        tree.column("details", width=480)

        for item in history:
            tree.insert(
                "",
                "end",
                values=(
                    item["event_time"],
                    item["event_type"],
                    item["details"],
                ),
            )
        tree.pack(fill="both", expand=True, padx=10, pady=10)

    @staticmethod
    def fmt(value):
        if value is None:
            return "—"
        return f"{float(value):.4f}"

    def refresh(self):
        self.ensure_connection()
        rows = list_alerts(
            self.connection,
            status=self.status_filter.get(),
            category=self.category_filter.get(),
            priority_max=int(self.priority_filter.get()),
            search=self.search_var.get().strip(),
        )
        self.current_rows = rows
        self.tree.delete(*self.tree.get_children())

        for row in rows:
            if row["status"] == "POTWIERDZONY":
                tag = "ack"
            elif row["status"] == "ZAMKNIĘTY":
                tag = "closed"
            elif row["priority"] == 1:
                tag = "p1"
            elif row["priority"] == 2:
                tag = "p2"
            elif row["priority"] == 3:
                tag = "p3"
            else:
                tag = ""

            self.tree.insert(
                "",
                "end",
                iid=str(row["id"]),
                tags=(tag,) if tag else (),
                values=(
                    row["priority"],
                    row["status"],
                    row["ticker"],
                    row["company_name"],
                    row["category"],
                    row["title"],
                    row["reason"],
                    self.fmt(row["current_value"]),
                    self.fmt(row["threshold_value"]),
                    row["event_date"],
                    row["first_seen"],
                    row["last_seen"],
                    row["source"],
                ),
            )

        active_rows = self.connection.execute(
            """
            SELECT category,priority,status
            FROM alerts
            WHERE status IN ('NOWY','POTWIERDZONY')
            """
        ).fetchall()
        self.metrics["active"].set(str(len(active_rows)))
        self.metrics["critical"].set(
            str(sum(1 for row in active_rows if row["priority"] == 1))
        )
        self.metrics["buy"].set(
            str(sum(1 for row in active_rows if row["category"] == "ZAKUP"))
        )
        self.metrics["risk"].set(
            str(sum(1 for row in active_rows if row["category"] == "RYZYKO"))
        )
        self.metrics["calendar"].set(
            str(sum(1 for row in active_rows if row["category"] == "KALENDARZ"))
        )
