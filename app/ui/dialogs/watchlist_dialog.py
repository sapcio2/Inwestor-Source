"""Okno dodawania i edycji pozycji Watchlisty."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Iterable

from app.core.services import fair_value_source
from app.decision.purchase_levels import calculate_purchase_levels


class WatchlistDialog(tk.Toplevel):
    """Modalny formularz pozycji Watchlisty."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        item: Any | None = None,
        groups: Iterable[str] = (),
        markets: Iterable[str] = (),
        currencies: Iterable[str] = (),
    ) -> None:
        super().__init__(parent)

        self.item = item
        self.result: dict[str, object] | None = None

        self.title(
            "Edytuj pozycję Watchlisty"
            if item is not None
            else "Dodaj pozycję Watchlisty"
        )
        self.resizable(False, False)
        self.transient(parent)

        self.ticker_var = tk.StringVar(
            value=item.ticker if item else ""
        )
        self.name_var = tk.StringVar(
            value=item.name if item else ""
        )
        self.market_var = tk.StringVar(
            value=item.market if item else "GPW"
        )
        self.currency_var = tk.StringVar(
            value=item.currency if item else "PLN"
        )
        self.group_var = tk.StringVar(
            value=item.group_name if item else ""
        )
        self.sector_var = tk.StringVar(
            value=item.sector if item else ""
        )
        self.index_name_var = tk.StringVar(
            value=item.index_name if item else ""
        )

        self.buy1_var = tk.StringVar(
            value=self._format_value(
                item.buy1 if item else None
            )
        )
        self.buy2_var = tk.StringVar(
            value=self._format_value(
                item.buy2 if item else None
            )
        )
        self.buy3_var = tk.StringVar(
            value=self._format_value(
                item.buy3 if item else None
            )
        )

        self.fair_value_var = tk.StringVar(
            value=self._format_value(
                item.fair_value if item else None
            )
        )
        self.stop_loss_var = tk.StringVar(
            value=self._format_value(
                item.stop_loss if item else None
            )
        )
        self.take_profit_var = tk.StringVar(
            value=self._format_value(
                item.take_profit if item else None
            )
        )
        self.target_weight_var = tk.StringVar(
            value=self._format_value(
                item.target_weight
                if item and item.target_weight is not None
                else 8
            )
        )

        self._groups = self._normalized_values(groups)
        self._markets = self._normalized_values(
            ("GPW", "USA", "XETRA", *markets)
        )
        self._currencies = self._normalized_values(
            ("PLN", "USD", "EUR", *currencies)
        )

        self._build_ui()
        self._configure_window(parent)

    @staticmethod
    def _normalized_values(
        values: Iterable[str],
    ) -> tuple[str, ...]:
        """Usuwa puste wartości i duplikaty, zachowując kolejność."""

        result: list[str] = []

        for value in values:
            normalized = str(value).strip()

            if normalized and normalized not in result:
                result.append(normalized)

        return tuple(result)

    @staticmethod
    def _format_value(value: object | None) -> str:
        if value is None:
            return ""

        return str(value)

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=14)
        container.grid(row=0, column=0, sticky="nsew")

        basic_frame = ttk.LabelFrame(
            container,
            text="Dane podstawowe",
            padding=10,
        )
        basic_frame.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        basic_frame.columnconfigure(1, weight=1)

        self.ticker_entry = self._add_entry(
            basic_frame,
            row=0,
            label="Ticker:",
            variable=self.ticker_var,
        )

        if self.item is not None:
            self.ticker_entry.configure(state="readonly")

        self._add_entry(
            basic_frame,
            row=1,
            label="Nazwa:",
            variable=self.name_var,
            width=32,
        )

        self._add_combobox(
            basic_frame,
            row=2,
            label="Rynek:",
            variable=self.market_var,
            values=self._markets,
            state="readonly",
        )

        self._add_combobox(
            basic_frame,
            row=3,
            label="Waluta:",
            variable=self.currency_var,
            values=self._currencies,
            state="readonly",
        )

        self._add_combobox(
            basic_frame,
            row=4,
            label="Grupa:",
            variable=self.group_var,
            values=self._groups,
            state="normal",
        )

        self._add_entry(
            basic_frame,
            row=5,
            label="Sektor:",
            variable=self.sector_var,
            width=32,
        )

        self._add_entry(
            basic_frame,
            row=6,
            label="Indeks:",
            variable=self.index_name_var,
            width=32,
        )

        levels_frame = ttk.LabelFrame(
            container,
            text="Poziomy i zarządzanie pozycją",
            padding=10,
        )
        levels_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(12, 0),
        )
        levels_frame.columnconfigure(1, weight=1)

        self._add_entry(
            levels_frame,
            row=0,
            label="Kup 1:",
            variable=self.buy1_var,
        )
        self._add_entry(
            levels_frame,
            row=1,
            label="Kup 2:",
            variable=self.buy2_var,
        )
        self._add_entry(
            levels_frame,
            row=2,
            label="Kup 3:",
            variable=self.buy3_var,
        )
        self.fair_value_entry = self._add_entry(
            levels_frame,
            row=3,
            label="Fair Value:",
            variable=self.fair_value_var,
        )
        self.fair_value_entry.bind(
            "<FocusOut>",
            self._on_fair_value_focus_out,
        )

        self._add_entry(
            levels_frame,
            row=4,
            label="Stop Loss:",
            variable=self.stop_loss_var,
        )
        self._add_entry(
            levels_frame,
            row=5,
            label="Take Profit:",
            variable=self.take_profit_var,
        )
        self._add_entry(
            levels_frame,
            row=6,
            label="Docelowy udział %:",
            variable=self.target_weight_var,
        )

        button_frame = ttk.Frame(container)
        button_frame.grid(
            row=2,
            column=0,
            sticky="e",
            pady=(14, 0),
        )

        ttk.Button(
            button_frame,
            text="Zapisz",
            command=self._save,
        ).pack(side="left")

        ttk.Button(
            button_frame,
            text="Anuluj",
            command=self._cancel,
        ).pack(side="left", padx=(8, 0))

        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    @staticmethod
    def _add_entry(
        parent: ttk.Frame,
        *,
        row: int,
        label: str,
        variable: tk.StringVar,
        width: int = 20,
    ) -> ttk.Entry:
        ttk.Label(
            parent,
            text=label,
        ).grid(
            row=row,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=4,
        )

        entry = ttk.Entry(
            parent,
            textvariable=variable,
            width=width,
        )
        entry.grid(
            row=row,
            column=1,
            sticky="ew",
            pady=4,
        )

        return entry

    @staticmethod
    def _add_combobox(
        parent: ttk.Frame,
        *,
        row: int,
        label: str,
        variable: tk.StringVar,
        values: tuple[str, ...],
        state: str,
    ) -> ttk.Combobox:
        ttk.Label(
            parent,
            text=label,
        ).grid(
            row=row,
            column=0,
            sticky="w",
            padx=(0, 12),
            pady=4,
        )

        combo = ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state=state,
            width=29,
        )
        combo.grid(
            row=row,
            column=1,
            sticky="ew",
            pady=4,
        )

        return combo

    def _configure_window(self, parent: tk.Misc) -> None:
        self.update_idletasks()

        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()

        width = self.winfo_reqwidth()
        height = self.winfo_reqheight()

        x = parent_x + max((parent_width - width) // 2, 0)
        y = parent_y + max((parent_height - height) // 2, 0)

        self.geometry(f"+{x}+{y}")
        self.grab_set()

        if self.item is None:
            self.ticker_entry.focus_set()
        else:
            self.name_var.set(self.name_var.get().strip())
            self.ticker_entry.focus_set()

    @staticmethod
    def _parse_optional_number(
        value: str,
        label: str,
    ) -> float | None:
        normalized = value.strip().replace(",", ".")

        if not normalized:
            return None

        try:
            number = float(normalized)
        except ValueError as exc:
            raise ValueError(
                f'Pole „{label}” musi zawierać poprawną liczbę.'
            ) from exc

        if number < 0:
            raise ValueError(
                f'Pole „{label}” nie może być ujemne.'
            )

        return number

    def _on_fair_value_focus_out(
        self,
        _event: tk.Event | None = None,
    ) -> None:
        """Uzupełnia puste poziomy zakupu po opuszczeniu pola FV."""

        self._fill_purchase_levels_from_fair_value()

    def _fill_purchase_levels_from_fair_value(self) -> None:
        """Wylicza Buy1–Buy3, nie nadpisując ręcznych wartości."""

        normalized = (
            self.fair_value_var.get()
            .strip()
            .replace(",", ".")
        )

        if not normalized:
            return

        try:
            fair_value = float(normalized)
            levels = calculate_purchase_levels(fair_value)
        except ValueError:
            return

        level_values = (
            (self.buy1_var, levels.buy1),
            (self.buy2_var, levels.buy2),
            (self.buy3_var, levels.buy3),
        )

        for variable, value in level_values:
            if not variable.get().strip():
                variable.set(self._format_value(value))

    def _save(self) -> None:
        self._fill_purchase_levels_from_fair_value()

        ticker = self.ticker_var.get().strip().upper()

        if not ticker:
            messagebox.showerror(
                "Watchlista",
                "Ticker nie może być pusty.",
                parent=self,
            )
            self.ticker_entry.focus_set()
            return

        name = self.name_var.get().strip() or ticker
        market = self.market_var.get().strip().upper() or "GPW"
        currency = self.currency_var.get().strip().upper() or "PLN"
        group_name = self.group_var.get().strip()
        sector = self.sector_var.get().strip()
        index_name = self.index_name_var.get().strip()

        try:
            buy1 = self._parse_optional_number(
                self.buy1_var.get(),
                "Kup 1",
            )
            buy2 = self._parse_optional_number(
                self.buy2_var.get(),
                "Kup 2",
            )
            buy3 = self._parse_optional_number(
                self.buy3_var.get(),
                "Kup 3",
            )

            fair_value = self._parse_optional_number(
                self.fair_value_var.get(),
                "Fair Value",
            )
            stop_loss = self._parse_optional_number(
                self.stop_loss_var.get(),
                "Stop Loss",
            )
            take_profit = self._parse_optional_number(
                self.take_profit_var.get(),
                "Take Profit",
            )
            target_weight = self._parse_optional_number(
                self.target_weight_var.get(),
                "Docelowy udział %",
            )
        except ValueError as exc:
            messagebox.showerror(
                "Watchlista",
                str(exc),
                parent=self,
            )
            return

        self.result = {
            "ticker": ticker,
            "name": name,
            "market": market,
            "currency": currency,
            "group_name": group_name,
            "sector": sector,
            "index_name": index_name,
            "buy1": buy1,
            "buy2": buy2,
            "buy3": buy3,
            "fair_value": fair_value,
            "fair_value_source": (
                fair_value_source.MANUAL
                if fair_value is not None
                else fair_value_source.UNKNOWN
            ),
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "target_weight": target_weight,
        }

        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def show(self) -> dict[str, object] | None:
        """Czeka na zamknięcie okna i zwraca dane formularza."""

        self.wait_window()
        return self.result
