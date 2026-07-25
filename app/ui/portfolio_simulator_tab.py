from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from app.config import REPORTS_DIR
from app.core.services.order_side import OrderSide
from app.database.db import connect, init_schema
from app.services.logging_service import LOG_PATH, log_exception
from app.services.portfolio_simulator import (
    available_instruments,
    save_scenario,
    simulate,
    simulation_history,
)


class ActionDialog(tk.Toplevel):
    def __init__(self, parent, symbol_map, initial=None):
        super().__init__(parent)
        self.result = None
        self.symbol_map = symbol_map
        initial = initial or {}

        self.title("Operacja symulacyjna")
        self.resizable(False, False)

        ttk.Label(self, text="Instrument").grid(
            row=0, column=0, sticky="w", padx=8, pady=5
        )
        self.symbol_var = tk.StringVar()
        self.combo = ttk.Combobox(
            self,
            textvariable=self.symbol_var,
            state="readonly",
            values=list(symbol_map.keys()),
            width=36,
        )
        self.combo.grid(row=0, column=1, padx=8, pady=5)

        ticker = initial.get("ticker", "")
        for label, value in symbol_map.items():
            if value == ticker:
                self.symbol_var.set(label)
                break
        if not self.symbol_var.get() and symbol_map:
            self.symbol_var.set(next(iter(symbol_map)))

        ttk.Label(self, text="Typ").grid(
            row=1, column=0, sticky="w", padx=8, pady=5
        )
        self.side_var = tk.StringVar(value=initial.get("side", OrderSide.BUY))
        ttk.Combobox(
            self,
            textvariable=self.side_var,
            state="readonly",
            values=[OrderSide.BUY, OrderSide.SELL],
            width=12,
        ).grid(row=1, column=1, sticky="w", padx=8, pady=5)

        ttk.Label(self, text="Liczba akcji").grid(
            row=2, column=0, sticky="w", padx=8, pady=5
        )
        self.qty_var = tk.StringVar(value=str(initial.get("quantity", 1)))
        ttk.Entry(self, textvariable=self.qty_var, width=16).grid(
            row=2, column=1, sticky="w", padx=8, pady=5
        )

        ttk.Label(self, text="Cena (puste = bieżąca)").grid(
            row=3, column=0, sticky="w", padx=8, pady=5
        )
        self.price_var = tk.StringVar(
            value="" if not initial.get("price") else str(initial["price"])
        )
        ttk.Entry(self, textvariable=self.price_var, width=16).grid(
            row=3, column=1, sticky="w", padx=8, pady=5
        )

        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, columnspan=2, pady=10)
        ttk.Button(buttons, text="Zapisz", command=self.save).pack(
            side="left", padx=4
        )
        ttk.Button(buttons, text="Anuluj", command=self.destroy).pack(
            side="left", padx=4
        )
        self.transient(parent)
        self.grab_set()

    def save(self):
        try:
            quantity = float(self.qty_var.get().replace(",", "."))
            price_text = self.price_var.get().strip().replace(",", ".")
            price = float(price_text) if price_text else 0.0
        except ValueError:
            messagebox.showerror(
                "Symulator", "Liczba akcji i cena muszą być liczbami.", parent=self
            )
            return
        if quantity <= 0 or price < 0:
            messagebox.showerror(
                "Symulator", "Liczba akcji musi być dodatnia.", parent=self
            )
            return
        self.result = {
            "ticker": self.symbol_map[self.symbol_var.get()],
            "side": self.side_var.get(),
            "quantity": quantity,
            "price": price,
        }
        self.destroy()


class PortfolioSimulatorTab(ttk.Frame):
    def __init__(self, parent, connection):
        super().__init__(parent, padding=10)
        self.connection = connection
        self.actions = []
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
        toolbar = ttk.LabelFrame(self, text="Parametry scenariusza", padding=8)
        toolbar.pack(fill="x", pady=(0, 8))

        ttk.Label(toolbar, text="Gotówka początkowa PLN").grid(
            row=0, column=0, padx=4, pady=4
        )
        self.cash_var = tk.StringVar(value="10000")
        ttk.Entry(toolbar, textvariable=self.cash_var, width=14).grid(
            row=0, column=1, padx=4, pady=4
        )

        ttk.Label(toolbar, text="Maks. waga pozycji %").grid(
            row=0, column=2, padx=4, pady=4
        )
        self.max_weight_var = tk.StringVar(value="12")
        ttk.Entry(toolbar, textvariable=self.max_weight_var, width=10).grid(
            row=0, column=3, padx=4, pady=4
        )

        ttk.Button(toolbar, text="Dodaj operację", command=self.add_action).grid(
            row=0, column=4, padx=5
        )
        ttk.Button(toolbar, text="Edytuj", command=self.edit_action).grid(
            row=0, column=5, padx=5
        )
        ttk.Button(toolbar, text="Usuń", command=self.delete_action).grid(
            row=0, column=6, padx=5
        )
        ttk.Button(toolbar, text="Symuluj", command=self.run_simulation).grid(
            row=0, column=7, padx=10
        )
        ttk.Button(toolbar, text="Zapisz scenariusz", command=self.save).grid(
            row=0, column=8, padx=5
        )
        ttk.Button(toolbar, text="Eksport raportu", command=self.export).grid(
            row=0, column=9, padx=5
        )

        metrics = ttk.Frame(self)
        metrics.pack(fill="x", pady=(0, 8))
        self.metrics = {}
        for i, (key, label) in enumerate([
            ("total", "Wartość po operacjach"),
            ("cash", "Gotówka po operacjach"),
            ("realized", "Wynik zrealizowany"),
            ("top3", "TOP 3"),
            ("top5", "TOP 5"),
        ]):
            box = ttk.LabelFrame(metrics, text=label, padding=8)
            box.grid(row=0, column=i, sticky="nsew", padx=4)
            metrics.columnconfigure(i, weight=1)
            var = tk.StringVar(value="—")
            ttk.Label(box, textvariable=var, font=("Sans", 12, "bold")).pack()
            self.metrics[key] = var

        panes = ttk.Panedwindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)

        top = ttk.Frame(panes)
        panes.add(top, weight=2)
        ttk.Label(top, text="Operacje scenariusza", font=("Sans", 11, "bold")).pack(anchor="w")
        self.actions_tree = ttk.Treeview(
            top,
            columns=("no", "ticker", "side", "qty", "price"),
            show="headings",
            height=7,
        )
        for col, heading, width in [
            ("no", "#", 45), ("ticker", "Ticker", 90), ("side", "Typ", 80),
            ("qty", "Liczba", 100), ("price", "Cena", 110),
        ]:
            self.actions_tree.heading(col, text=heading)
            self.actions_tree.column(col, width=width, anchor="center")
        self.actions_tree.pack(fill="both", expand=True, pady=4)

        middle = ttk.Frame(panes)
        panes.add(middle, weight=4)
        ttk.Label(middle, text="Portfel po symulacji", font=("Sans", 11, "bold")).pack(anchor="w")
        self.positions_tree = ttk.Treeview(
            middle,
            columns=("ticker", "name", "shares", "avg", "price", "value", "gain", "return", "weight"),
            show="headings",
        )
        for col, heading, width in [
            ("ticker", "Ticker", 75), ("name", "Spółka", 160),
            ("shares", "Akcje", 90), ("avg", "Śr. cena", 90),
            ("price", "Kurs", 90), ("value", "Wartość PLN", 110),
            ("gain", "Zysk PLN", 100), ("return", "Zwrot %", 80),
            ("weight", "Waga %", 80),
        ]:
            self.positions_tree.heading(col, text=heading)
            self.positions_tree.column(col, width=width, anchor="center")
        self.positions_tree.pack(fill="both", expand=True, pady=4)

        bottom = ttk.Panedwindow(panes, orient="horizontal")
        panes.add(bottom, weight=2)

        left = ttk.Frame(bottom)
        bottom.add(left, weight=2)
        ttk.Label(left, text="Test odporności", font=("Sans", 11, "bold")).pack(anchor="w")
        self.stress_tree = ttk.Treeview(
            left,
            columns=("change", "value", "difference"),
            show="headings",
            height=6,
        )
        for col, heading, width in [
            ("change", "Zmiana rynku", 110),
            ("value", "Wartość portfela", 150),
            ("difference", "Zmiana PLN", 130),
        ]:
            self.stress_tree.heading(col, text=heading)
            self.stress_tree.column(col, width=width, anchor="center")
        self.stress_tree.pack(fill="both", expand=True, pady=4)

        right = ttk.Frame(bottom)
        bottom.add(right, weight=3)
        ttk.Label(right, text="Ostrzeżenia", font=("Sans", 11, "bold")).pack(anchor="w")
        self.warnings = tk.Text(right, wrap="word", height=8)
        self.warnings.pack(fill="both", expand=True, pady=4)

        ttk.Label(self, text="Historia scenariuszy", font=("Sans", 11, "bold")).pack(anchor="w", pady=(8, 0))
        self.history_tree = ttk.Treeview(
            self,
            columns=("date", "name", "total", "cash", "realized", "top3"),
            show="headings",
            height=6,
        )
        for col, heading, width in [
            ("date", "Data", 145), ("name", "Nazwa", 220),
            ("total", "Wartość", 120), ("cash", "Gotówka", 110),
            ("realized", "Wynik", 110), ("top3", "TOP3 %", 80),
        ]:
            self.history_tree.heading(col, text=heading)
            self.history_tree.column(col, width=width, anchor="center")
        self.history_tree.pack(fill="x", pady=4)
        self.history_tree.bind("<Double-1>", lambda event: self.load_history())

    def refresh_symbols(self):
        self.ensure_connection()
        items = available_instruments(self.connection)
        self.symbol_map = {
            f"{item['ticker']} — {item['name']}": item["ticker"]
            for item in items
        }

    def refresh_actions(self):
        self.actions_tree.delete(*self.actions_tree.get_children())
        for index, action in enumerate(self.actions, start=1):
            self.actions_tree.insert(
                "", "end", iid=str(index - 1),
                values=(
                    index, action["ticker"], action["side"],
                    f"{action['quantity']:.2f}",
                    "bieżąca" if not action["price"] else f"{action['price']:.4f}",
                ),
            )

    def selected_action_index(self):
        selected = self.actions_tree.selection()
        if not selected:
            messagebox.showinfo("Symulator", "Najpierw wybierz operację.")
            return None
        return int(selected[0])

    def add_action(self):
        dialog = ActionDialog(self, self.symbol_map)
        self.wait_window(dialog)
        if dialog.result:
            self.actions.append(dialog.result)
            self.refresh_actions()

    def edit_action(self):
        index = self.selected_action_index()
        if index is None:
            return
        dialog = ActionDialog(self, self.symbol_map, self.actions[index])
        self.wait_window(dialog)
        if dialog.result:
            self.actions[index] = dialog.result
            self.refresh_actions()

    def delete_action(self):
        index = self.selected_action_index()
        if index is None:
            return
        del self.actions[index]
        self.refresh_actions()

    @staticmethod
    def parse_number(text, label):
        try:
            return float(text.replace(",", "."))
        except ValueError as exc:
            raise ValueError(f"Pole „{label}” musi być liczbą.") from exc

    def run_simulation(self):
        self.ensure_connection()
        try:
            cash = self.parse_number(self.cash_var.get(), "Gotówka")
            max_weight = self.parse_number(
                self.max_weight_var.get(), "Maksymalna waga"
            )
            result = simulate(
                self.connection,
                self.actions,
                starting_cash_pln=cash,
                max_position_pct=max_weight,
            )
        except Exception as exc:
            log_exception("Symulator portfela", exc)
            messagebox.showerror(
                "Symulator",
                f"{exc}\n\nSzczegóły zapisano w:\n{LOG_PATH}",
            )
            return
        self.current_result = result
        self.show_result(result)

    def show_result(self, result):
        self.metrics["total"].set(f"{result['projected_total_pln']:,.2f} zł")
        self.metrics["cash"].set(f"{result['cash_after_pln']:,.2f} zł")
        self.metrics["realized"].set(f"{result['realized_pln']:+,.2f} zł")
        self.metrics["top3"].set(f"{result['top3_pct']:.1f}%")
        self.metrics["top5"].set(f"{result['top5_pct']:.1f}%")

        self.positions_tree.delete(*self.positions_tree.get_children())
        for row in result["positions"]:
            self.positions_tree.insert(
                "", "end",
                values=(
                    row["ticker"], row["name"], f"{row['shares']:.2f}",
                    f"{row['avg_price']:.4f}", f"{row['price']:.4f}",
                    f"{row['value_pln']:,.2f}", f"{row['gain_pln']:+,.2f}",
                    f"{row['return_pct']:+.2f}", f"{row['weight_pct']:.2f}",
                ),
            )

        self.stress_tree.delete(*self.stress_tree.get_children())
        for row in result["stress"]:
            self.stress_tree.insert(
                "", "end",
                values=(
                    f"{row['change_pct']:+.0f}%",
                    f"{row['portfolio_value']:,.2f} zł",
                    f"{row['difference']:+,.2f} zł",
                ),
            )

        self.warnings.delete("1.0", "end")
        if result["warnings"]:
            for warning in result["warnings"]:
                self.warnings.insert("end", f"• {warning}\n")
        else:
            self.warnings.insert("end", "Brak ostrzeżeń mechanicznych.")

    def save(self):
        if not self.current_result:
            messagebox.showinfo("Symulator", "Najpierw uruchom symulację.")
            return
        name = simpledialog.askstring(
            "Symulator", "Nazwa scenariusza:", initialvalue="Scenariusz"
        )
        if not name:
            return
        try:
            scenario_id = save_scenario(
                self.connection, name, self.current_result
            )
            self.refresh_history()
            messagebox.showinfo(
                "Symulator", f"Zapisano scenariusz nr {scenario_id}."
            )
        except Exception as exc:
            log_exception("Zapis symulacji", exc)
            messagebox.showerror("Symulator", str(exc))

    def refresh_history(self):
        self.ensure_connection()
        self.history_tree.delete(*self.history_tree.get_children())
        for row in simulation_history(self.connection):
            self.history_tree.insert(
                "", "end", iid=str(row["id"]),
                values=(
                    row["created_at"], row["name"],
                    f"{row['projected_total_pln']:,.2f}",
                    f"{row['cash_after_pln']:,.2f}",
                    f"{row['realized_pln']:+,.2f}",
                    f"{row['top3_pct']:.1f}",
                ),
            )

    def load_history(self):
        selected = self.history_tree.selection()
        if not selected:
            return
        row = self.connection.execute(
            "SELECT scenario_json FROM portfolio_simulations WHERE id=?",
            (int(selected[0]),),
        ).fetchone()
        if row:
            result = json.loads(row["scenario_json"])
            self.current_result = result
            self.show_result(result)

    def export(self):
        if not self.current_result:
            messagebox.showinfo("Symulator", "Najpierw uruchom symulację.")
            return
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        destination = filedialog.asksaveasfilename(
            title="Eksport symulacji",
            initialdir=str(REPORTS_DIR),
            initialfile="symulacja_portfela.txt",
            defaultextension=".txt",
            filetypes=[("Plik tekstowy", "*.txt")],
        )
        if not destination:
            return
        result = self.current_result
        lines = [
            "INWESTOR 1.6 — SYMULACJA PORTFELA",
            f"Data: {result['created_at']}",
            "",
            f"Gotówka początkowa: {result['starting_cash_pln']:.2f} zł",
            f"Gotówka po operacjach: {result['cash_after_pln']:.2f} zł",
            f"Wartość portfela po operacjach: {result['projected_total_pln']:.2f} zł",
            f"Wynik zrealizowany: {result['realized_pln']:.2f} zł",
            f"TOP 3: {result['top3_pct']:.2f}%",
            f"TOP 5: {result['top5_pct']:.2f}%",
            "",
            "OPERACJE:",
        ]
        for action in result["actions"]:
            lines.append(
                f"- {action['side']} {action['quantity']:.2f} "
                f"{action['ticker']} po {action['price']:.4f} "
                f"{action['currency']}; kwota {action['amount_pln']:.2f} zł"
            )
        lines.append("")
        lines.append("POZYCJE PO SYMULACJI:")
        for row in result["positions"]:
            lines.append(
                f"- {row['ticker']}: {row['shares']:.2f} akcji, "
                f"waga {row['weight_pct']:.2f}%, "
                f"wartość {row['value_pln']:.2f} zł"
            )
        lines.append("")
        lines.append("OSTRZEŻENIA:")
        lines.extend(f"- {item}" for item in result["warnings"])
        lines.append("")
        lines.append(
            "Symulacja nie zapisuje fikcyjnych transakcji w historii portfela."
        )
        Path(destination).write_text("\n".join(lines), encoding="utf-8")
        messagebox.showinfo("Eksport", f"Zapisano:\n{destination}")
