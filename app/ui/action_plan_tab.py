from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from app.database.db import connect, init_schema
from app.decision.action_planner import (
    VALID_ACTIONS,
    VALID_STATUSES,
    build_action_plan,
    build_cash_plan,
    create_decision,
    decision_history,
    decision_performance,
    save_cash_plan,
    update_decision_status,
)
from app.services.logging_service import LOG_PATH, log_exception


class DecisionDialog(tk.Toplevel):
    def __init__(self, parent, row):
        super().__init__(parent)
        self.result = None
        self.row = row
        self.title(f"Zapisz decyzję — {row['ticker']}")
        self.resizable(False, False)

        fields = ttk.Frame(self, padding=12)
        fields.pack(fill="both", expand=True)

        self.action = tk.StringVar(
            value=(
                "KUP"
                if row["decision"] == "DOKUPUJ ZGODNIE Z PLANEM"
                else "TRZYMAJ"
                if row["decision"] == "TRZYMAJ"
                else "OBSERWUJ"
            )
        )
        self.status = tk.StringVar(value="PLANOWANA")
        self.shares = tk.StringVar(value="0")
        self.price = tk.StringVar(value=f"{row['current_price']:.4f}")
        self.target = tk.StringVar(value="0")
        self.stop = tk.StringVar(value="0")
        self.reason = tk.StringVar(
            value="; ".join(row["key_reasons"][:3])
        )

        specs = [
            ("Działanie", self.action, VALID_ACTIONS, None),
            ("Status", self.status, VALID_STATUSES, None),
            ("Planowana liczba akcji", self.shares, None, 14),
            ("Cena planowana", self.price, None, 14),
            ("Cena docelowa", self.target, None, 14),
            ("Stop-loss", self.stop, None, 14),
            ("Powód", self.reason, None, 46),
        ]

        for index, (label, variable, values, width) in enumerate(specs):
            ttk.Label(fields, text=label).grid(
                row=index, column=0, sticky="w", padx=5, pady=5
            )
            if values:
                widget = ttk.Combobox(
                    fields,
                    textvariable=variable,
                    values=values,
                    state="readonly",
                    width=20,
                )
            else:
                widget = ttk.Entry(
                    fields,
                    textvariable=variable,
                    width=width,
                )
            widget.grid(row=index, column=1, padx=5, pady=5)

        ttk.Label(fields, text="Notatka").grid(
            row=len(specs), column=0, sticky="nw", padx=5, pady=5
        )
        self.note = tk.Text(fields, width=48, height=5, wrap="word")
        self.note.grid(row=len(specs), column=1, padx=5, pady=5)

        buttons = ttk.Frame(fields)
        buttons.grid(row=len(specs) + 1, column=0, columnspan=2, pady=10)
        ttk.Button(
            buttons, text="Zapisz", command=self.save,
            style="Accent.TButton"
        ).pack(side="left", padx=4)
        ttk.Button(
            buttons, text="Anuluj", command=self.destroy
        ).pack(side="left", padx=4)

        self.transient(parent)
        self.grab_set()

    @staticmethod
    def number(value, label):
        try:
            return float(value.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{label}” musi być liczbą.") from exc

    def save(self):
        try:
            self.result = {
                "ticker": self.row["ticker"],
                "company_name": self.row["name"],
                "action": self.action.get(),
                "status": self.status.get(),
                "planned_shares": self.number(self.shares.get(), "Liczba akcji"),
                "planned_price": self.number(self.price.get(), "Cena planowana"),
                "target_price": self.number(self.target.get(), "Cena docelowa"),
                "stop_price": self.number(self.stop.get(), "Stop-loss"),
                "engine_score": self.row["total_score"],
                "confidence": self.row["confidence"],
                "reason": self.reason.get().strip(),
                "note": self.note.get("1.0", "end").strip(),
            }
        except Exception as exc:
            messagebox.showerror("Decyzja", str(exc), parent=self)
            return
        self.destroy()


class ActionPlanTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=12)
        self.connection = connection
        self.plan = None
        self.action_rows = []
        self.cash_plan = None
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
            text="Plan działań i historia decyzji 3.2",
            style="Title.TLabel",
        ).pack(side="left")
        ttk.Button(
            header,
            text="Przelicz plan",
            command=self.refresh,
            style="Accent.TButton",
        ).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        self.today_page = ttk.Frame(self.notebook, padding=8)
        self.history_page = ttk.Frame(self.notebook, padding=8)
        self.cash_page = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(self.today_page, text="Działania na dziś")
        self.notebook.add(self.history_page, text="Historia decyzji")
        self.notebook.add(self.cash_page, text="Plan gotówki")

        self._build_today()
        self._build_history()
        self._build_cash()

    def _build_today(self):
        toolbar = ttk.Frame(self.today_page)
        toolbar.pack(fill="x")
        self.today_summary = tk.StringVar(value="")
        ttk.Label(
            toolbar, textvariable=self.today_summary,
            style="Muted.TLabel"
        ).pack(side="left")
        ttk.Button(
            toolbar, text="Zapisz decyzję dla pozycji",
            command=self.save_selected_decision,
        ).pack(side="right")

        columns = (
            "group", "ticker", "name", "score", "confidence",
            "weight", "signal", "decision", "conditions"
        )
        headings = (
            "Grupa", "Ticker", "Spółka", "Ocena", "Pewność",
            "Waga %", "Sygnał", "Decyzja", "Warunki działania"
        )
        widths = (115, 70, 155, 65, 70, 70, 115, 210, 430)
        frame = ttk.Frame(self.today_page)
        frame.pack(fill="both", expand=True, pady=6)
        self.today_tree = ttk.Treeview(
            frame, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.today_tree.heading(col, text=heading)
            self.today_tree.column(col, width=width, anchor="center")
        self.today_tree.tag_configure("DOKUPUJ", background="#cfe8cf")
        self.today_tree.tag_configure("TRZYMAJ", background="#e2f0d9")
        self.today_tree.tag_configure("OBSERWUJ", background="#fff2cc")
        self.today_tree.tag_configure("NIE ZWIĘKSZAJ", background="#fce5cd")
        self.today_tree.tag_configure("WERYFIKUJ", background="#f4cccc")
        ybar = ttk.Scrollbar(frame, orient="vertical", command=self.today_tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=self.today_tree.xview)
        self.today_tree.configure(
            yscrollcommand=ybar.set, xscrollcommand=xbar.set
        )
        self.today_tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

    def _build_history(self):
        toolbar = ttk.Frame(self.history_page)
        toolbar.pack(fill="x")
        ttk.Button(
            toolbar, text="Oznacz jako wykonaną",
            command=lambda: self.change_status("WYKONANA"),
        ).pack(side="left", padx=3)
        ttk.Button(
            toolbar, text="Anuluj decyzję",
            command=lambda: self.change_status("ANULOWANA"),
        ).pack(side="left", padx=3)
        ttk.Button(
            toolbar, text="Zamknij decyzję",
            command=lambda: self.change_status("ZAMKNIĘTA"),
        ).pack(side="left", padx=3)
        ttk.Button(
            toolbar, text="Odśwież",
            command=self.refresh_history,
        ).pack(side="right")

        columns = (
            "date", "ticker", "action", "status", "shares", "price",
            "target", "stop", "score", "confidence", "current",
            "result", "age", "reason"
        )
        headings = (
            "Data", "Ticker", "Działanie", "Status", "Akcje", "Cena",
            "Cel", "Stop", "Ocena", "Pewność", "Kurs",
            "Wynik %", "Wiek", "Powód"
        )
        widths = (
            135, 70, 85, 95, 70, 80, 80, 80, 65, 70,
            80, 75, 80, 360
        )
        frame = ttk.Frame(self.history_page)
        frame.pack(fill="both", expand=True, pady=6)
        self.history_tree = ttk.Treeview(
            frame, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        ybar = ttk.Scrollbar(frame, orient="vertical", command=self.history_tree.yview)
        xbar = ttk.Scrollbar(frame, orient="horizontal", command=self.history_tree.xview)
        self.history_tree.configure(
            yscrollcommand=ybar.set, xscrollcommand=xbar.set
        )
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

    def _build_cash(self):
        controls = ttk.LabelFrame(
            self.cash_page, text="Parametry wykorzystania gotówki", padding=8
        )
        controls.pack(fill="x")

        self.cash_var = tk.StringVar(value="40000")
        self.reserve_var = tk.StringVar(value="35")
        self.max_weight_var = tk.StringVar(value="12")
        self.tranche_var = tk.StringVar(value="25")

        specs = [
            ("Gotówka PLN", self.cash_var),
            ("Rezerwa %", self.reserve_var),
            ("Maks. waga pozycji %", self.max_weight_var),
            ("Maks. transza % środków", self.tranche_var),
        ]
        for index, (label, variable) in enumerate(specs):
            ttk.Label(controls, text=label).grid(
                row=0, column=index * 2, padx=4, pady=4
            )
            ttk.Entry(
                controls, textvariable=variable, width=12
            ).grid(row=0, column=index * 2 + 1, padx=4, pady=4)

        ttk.Button(
            controls, text="Wylicz plan",
            command=self.calculate_cash_plan,
            style="Accent.TButton",
        ).grid(row=0, column=8, padx=8)
        ttk.Button(
            controls, text="Zapisz plan",
            command=self.save_current_cash_plan,
        ).grid(row=0, column=9, padx=4)

        self.cash_summary = tk.StringVar(value="")
        ttk.Label(
            self.cash_page, textvariable=self.cash_summary,
            style="Muted.TLabel"
        ).pack(anchor="w", pady=6)

        columns = (
            "ticker", "name", "score", "confidence", "signal",
            "action", "price", "quantity", "amount", "current_weight",
            "projected_weight"
        )
        headings = (
            "Ticker", "Spółka", "Ocena", "Pewność", "Sygnał",
            "Działanie", "Kurs", "Liczba", "Kwota PLN",
            "Waga teraz %", "Waga po %"
        )
        widths = (70, 160, 65, 70, 110, 135, 80, 75, 110, 90, 85)
        self.cash_tree = ttk.Treeview(
            self.cash_page, columns=columns, show="headings"
        )
        for col, heading, width in zip(columns, headings, widths):
            self.cash_tree.heading(col, text=heading)
            self.cash_tree.column(col, width=width, anchor="center")
        self.cash_tree.pack(fill="both", expand=True)

    @staticmethod
    def number(value, label):
        try:
            return float(value.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{label}” musi być liczbą.") from exc

    def refresh(self):
        self.ensure_connection()
        try:
            self.plan = build_action_plan(self.connection)
        except Exception as exc:
            log_exception("Plan działań 3.2", exc)
            messagebox.showerror(
                "Plan działań",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return

        self.action_rows = []
        self.today_tree.delete(*self.today_tree.get_children())
        order = ["DOKUPUJ", "TRZYMAJ", "OBSERWUJ", "NIE ZWIĘKSZAJ", "WERYFIKUJ"]
        for group in order:
            for row in self.plan["sections"][group]:
                index = len(self.action_rows)
                self.action_rows.append(row)
                self.today_tree.insert(
                    "", "end", iid=str(index), tags=(group,),
                    values=(
                        group,
                        row["ticker"],
                        row["name"],
                        row["total_score"],
                        f"{row['confidence']}%",
                        f"{row['weight_pct']:.2f}",
                        row["watch_signal"],
                        row["decision"],
                        "; ".join(row["conditions"]),
                    ),
                )

        counts = {
            group: len(self.plan["sections"][group])
            for group in order
        }
        self.today_summary.set(
            f"Ocena portfela {self.plan['portfolio_score']}/100, "
            f"pewność {self.plan['confidence']}% | "
            f"dokupuj {counts['DOKUPUJ']}, trzymaj {counts['TRZYMAJ']}, "
            f"obserwuj {counts['OBSERWUJ']}, weryfikuj "
            f"{counts['WERYFIKUJ'] + counts['NIE ZWIĘKSZAJ']}"
        )
        self.refresh_history()

    def save_selected_decision(self):
        selected = self.today_tree.selection()
        if not selected:
            messagebox.showinfo(
                "Plan działań", "Najpierw wybierz pozycję."
            )
            return
        row = self.action_rows[int(selected[0])]
        dialog = DecisionDialog(self, row)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            decision_id = create_decision(
                self.connection, **dialog.result
            )
            self.refresh_history()
            messagebox.showinfo(
                "Plan działań",
                f"Zapisano decyzję nr {decision_id}.",
            )
        except Exception as exc:
            log_exception("Zapis decyzji", exc)
            messagebox.showerror("Plan działań", str(exc))

    def refresh_history(self):
        self.ensure_connection()
        self.history_tree.delete(*self.history_tree.get_children())
        for row in decision_history(self.connection):
            performance = decision_performance(row)
            self.history_tree.insert(
                "", "end", iid=str(row["id"]),
                values=(
                    row["created_at"],
                    row["ticker"],
                    row["action"],
                    row["status"],
                    f"{row['planned_shares']:.2f}",
                    f"{row['planned_price']:.4f}",
                    f"{row['target_price']:.4f}",
                    f"{row['stop_price']:.4f}",
                    row["engine_score"],
                    f"{row['confidence']}%",
                    f"{(row['current_price'] or 0):.4f}",
                    f"{performance['return_pct']:+.2f}",
                    f"{performance['age_days']} dni",
                    row["reason"],
                ),
            )

    def change_status(self, status):
        selected = self.history_tree.selection()
        if not selected:
            messagebox.showinfo(
                "Historia decyzji", "Najpierw wybierz decyzję."
            )
            return
        execution_price = 0.0
        execution_shares = 0.0
        note = ""
        if status in {"WYKONANA", "ZAMKNIĘTA"}:
            price = simpledialog.askstring(
                "Historia decyzji",
                "Cena wykonania / zamknięcia (opcjonalnie):",
                parent=self,
            )
            shares = simpledialog.askstring(
                "Historia decyzji",
                "Liczba akcji (opcjonalnie):",
                parent=self,
            )
            note = simpledialog.askstring(
                "Historia decyzji",
                "Komentarz (opcjonalnie):",
                parent=self,
            ) or ""
            try:
                execution_price = (
                    float(price.replace(",", ".")) if price else 0.0
                )
                execution_shares = (
                    float(shares.replace(",", ".")) if shares else 0.0
                )
            except ValueError:
                messagebox.showerror(
                    "Historia decyzji", "Cena i liczba muszą być liczbami."
                )
                return
        try:
            update_decision_status(
                self.connection,
                int(selected[0]),
                status,
                execution_price,
                execution_shares,
                note,
            )
            self.refresh_history()
        except Exception as exc:
            messagebox.showerror("Historia decyzji", str(exc))

    def calculate_cash_plan(self):
        try:
            self.cash_plan = build_cash_plan(
                self.connection,
                self.number(self.cash_var.get(), "Gotówka"),
                self.number(self.reserve_var.get(), "Rezerwa"),
                self.number(self.max_weight_var.get(), "Maksymalna waga"),
                self.number(self.tranche_var.get(), "Maksymalna transza"),
            )
        except Exception as exc:
            log_exception("Plan gotówki", exc)
            messagebox.showerror("Plan gotówki", str(exc))
            return

        plan = self.cash_plan
        self.cash_summary.set(
            f"Gotówka {plan['available_cash']:,.2f} zł | "
            f"rezerwa {plan['reserve']:,.2f} zł | "
            f"do wykorzystania {plan['deployable']:,.2f} zł | "
            f"przydzielono {plan['allocated']:,.2f} zł | "
            f"pozostało {plan['remaining']:,.2f} zł"
        )
        self.cash_tree.delete(*self.cash_tree.get_children())
        for row in plan["rows"]:
            self.cash_tree.insert(
                "", "end",
                values=(
                    row["ticker"],
                    row["name"],
                    row["score"],
                    f"{row['confidence']}%",
                    row["signal"],
                    row["action"],
                    f"{row['price']:.4f}",
                    row["quantity"],
                    f"{row['amount_pln']:,.2f}",
                    f"{row['current_weight']:.2f}",
                    f"{row['projected_weight']:.2f}",
                ),
            )

    def save_current_cash_plan(self):
        if not self.cash_plan:
            messagebox.showinfo(
                "Plan gotówki", "Najpierw wylicz plan."
            )
            return
        try:
            plan_id = save_cash_plan(self.connection, self.cash_plan)
            messagebox.showinfo(
                "Plan gotówki", f"Zapisano plan nr {plan_id}."
            )
        except Exception as exc:
            messagebox.showerror("Plan gotówki", str(exc))
