"""Dialog wyboru widocznych kolumn Watchlisty."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk


class WatchlistColumnsDialog(tk.Toplevel):
    """Modalne okno wyboru kolumn wyświetlanych w Watchliście."""

    def __init__(
        self,
        parent,
        *,
        columns,
        selected,
    ) -> None:
        super().__init__(parent)

        self.title("Widoczne kolumny Watchlisty")
        self.transient(parent)
        self.resizable(False, True)

        self._columns = tuple(columns)
        self._selected = set(selected)
        self._variables: dict[str, tk.BooleanVar] = {}
        self.result: tuple[str, ...] | None = None

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        container = ttk.Frame(
            self,
            padding=12,
        )
        container.pack(fill="both", expand=True)

        ttk.Label(
            container,
            text=(
                "Zaznacz kolumny, które mają być widoczne "
                "w tabeli Watchlisty."
            ),
            wraplength=420,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        list_frame = ttk.Frame(container)
        list_frame.pack(fill="both", expand=True)

        canvas = tk.Canvas(
            list_frame,
            borderwidth=0,
            highlightthickness=0,
            width=420,
            height=430,
        )
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=canvas.yview,
        )
        checks = ttk.Frame(canvas)

        checks.bind(
            "<Configure>",
            lambda _event: canvas.configure(
                scrollregion=canvas.bbox("all"),
            ),
        )

        canvas.create_window(
            (0, 0),
            window=checks,
            anchor="nw",
        )
        canvas.configure(
            yscrollcommand=scrollbar.set,
        )

        canvas.pack(
            side="left",
            fill="both",
            expand=True,
        )
        scrollbar.pack(
            side="right",
            fill="y",
        )

        for column, heading in self._columns:
            variable = tk.BooleanVar(
                value=column in self._selected,
            )
            self._variables[column] = variable

            ttk.Checkbutton(
                checks,
                text=heading,
                variable=variable,
            ).pack(
                anchor="w",
                fill="x",
                pady=2,
            )

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=(12, 0))

        ttk.Button(
            actions,
            text="Wszystkie",
            command=self._select_all,
        ).pack(side="left")

        ttk.Button(
            actions,
            text="Domyślne",
            command=self._select_default,
        ).pack(side="left", padx=(6, 0))

        ttk.Button(
            actions,
            text="Anuluj",
            command=self._cancel,
        ).pack(side="right")

        ttk.Button(
            actions,
            text="Zastosuj",
            command=self._accept,
        ).pack(side="right", padx=(0, 6))

    def _select_all(self) -> None:
        """Zaznacza wszystkie kolumny."""

        for variable in self._variables.values():
            variable.set(True)

    def _select_default(self) -> None:
        """Przywraca zestaw przekazany przy otwarciu dialogu."""

        for column, variable in self._variables.items():
            variable.set(column in self._selected)

    def _accept(self) -> None:
        """Zapisuje wybór i zamyka dialog."""

        selected = tuple(
            column
            for column, _heading in self._columns
            if self._variables[column].get()
        )

        if not selected:
            messagebox.showwarning(
                "Widoczne kolumny",
                "Wybierz co najmniej jedną kolumnę.",
                parent=self,
            )
            return

        self.result = selected
        self.destroy()

    def _cancel(self) -> None:
        """Anuluje zmiany."""

        self.result = None
        self.destroy()

    def show(self) -> tuple[str, ...] | None:
        """Wyświetla modalny dialog i zwraca wybrane kolumny."""

        self.grab_set()
        self.wait_window()

        return self.result
