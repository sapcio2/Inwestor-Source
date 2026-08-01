"""Dialog wyboru i kolejności kolumn Watchlisty."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk


class WatchlistColumnsDialog(tk.Toplevel):
    def __init__(self, parent, *, columns, selected) -> None:
        super().__init__(parent)
        self.title("Kolumny Watchlisty")
        self.transient(parent)
        self.resizable(False, True)
        self._columns = list(columns)
        self._initial_columns = tuple(columns)
        self._selected = set(selected)
        self._variables: dict[str, tk.BooleanVar] = {}
        self.result: tuple[str, ...] | None = None
        self.listbox: tk.Listbox
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _build(self) -> None:
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)
        ttk.Label(
            container,
            text=(
                "Zaznacz widoczne kolumny. Wybierz pozycję "
                "i użyj przycisków Wyżej lub Niżej."
            ),
            wraplength=470,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        body = ttk.Frame(container)
        body.pack(fill="both", expand=True)
        list_frame = ttk.Frame(body)
        list_frame.pack(side="left", fill="both", expand=True)

        self.listbox = tk.Listbox(
            list_frame,
            width=42,
            height=22,
            exportselection=False,
            activestyle="dotbox",
        )
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=self.listbox.yview,
        )
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for column, heading in self._columns:
            self._variables[column] = tk.BooleanVar(
                value=column in self._selected
            )
            self.listbox.insert("end", self._row_label(column, heading))

        self.listbox.bind("<Double-Button-1>", lambda _e: self._toggle_current())
        self.listbox.bind("<space>", lambda _e: self._toggle_current())

        move = ttk.Frame(body)
        move.pack(side="left", padx=(10, 0), anchor="n")
        ttk.Button(move, text="▲ Wyżej", command=self._move_up, width=12).pack(fill="x")
        ttk.Button(move, text="▼ Niżej", command=self._move_down, width=12).pack(fill="x", pady=(6, 0))
        ttk.Button(move, text="☑ Pokaż/ukryj", command=self._toggle_current, width=12).pack(fill="x", pady=(18, 0))

        actions = ttk.Frame(container)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Wszystkie", command=self._select_all).pack(side="left")
        ttk.Button(actions, text="Domyślne", command=self._select_default).pack(side="left", padx=(6, 0))
        ttk.Button(actions, text="Anuluj", command=self._cancel).pack(side="right")
        ttk.Button(actions, text="Zastosuj", command=self._accept).pack(side="right", padx=(0, 6))

        if self._columns:
            self.listbox.selection_set(0)
            self.listbox.activate(0)

    def _row_label(self, column: str, heading: str) -> str:
        variable = self._variables.get(column)
        visible = column in self._selected if variable is None else bool(variable.get())
        return f"{'☑' if visible else '☐'}  {heading}"

    def _refresh_list(self, selected_index=None) -> None:
        self.listbox.delete(0, "end")
        for column, heading in self._columns:
            self.listbox.insert("end", self._row_label(column, heading))
        if selected_index is not None and self._columns:
            selected_index = max(0, min(selected_index, len(self._columns) - 1))
            self.listbox.selection_set(selected_index)
            self.listbox.activate(selected_index)
            self.listbox.see(selected_index)

    def _current_index(self):
        selection = self.listbox.curselection()
        return None if not selection else int(selection[0])

    @staticmethod
    def move_item(items, index: int, offset: int):
        values = list(items)
        target = index + offset
        if index < 0 or index >= len(values) or target < 0 or target >= len(values):
            return tuple(values), index
        values[index], values[target] = values[target], values[index]
        return tuple(values), target

    def _move_up(self) -> None:
        index = self._current_index()
        if index is None:
            return
        moved, index = self.move_item(self._columns, index, -1)
        self._columns = list(moved)
        self._refresh_list(index)

    def _move_down(self) -> None:
        index = self._current_index()
        if index is None:
            return
        moved, index = self.move_item(self._columns, index, 1)
        self._columns = list(moved)
        self._refresh_list(index)

    def _toggle_current(self):
        index = self._current_index()
        if index is None:
            return "break"
        column, _heading = self._columns[index]
        variable = self._variables[column]
        variable.set(not variable.get())
        self._refresh_list(index)
        return "break"

    def _select_all(self) -> None:
        for variable in self._variables.values():
            variable.set(True)

        refresh = getattr(self, "_refresh_list", None)
        current_index = getattr(self, "_current_index", None)

        if callable(refresh):
            selected_index = (
                current_index()
                if callable(current_index)
                else None
            )
            refresh(selected_index)

    def _select_default(self) -> None:
        initial_columns = getattr(
            self,
            "_initial_columns",
            None,
        )

        if initial_columns is not None:
            self._columns = list(initial_columns)

        selected = set(getattr(self, "_selected", ()))

        for column, variable in self._variables.items():
            variable.set(column in selected)

        refresh = getattr(self, "_refresh_list", None)

        if callable(refresh):
            refresh(0)

    def _accept(self) -> None:
        selected = tuple(
            column for column, _heading in self._columns
            if self._variables[column].get()
        )
        if not selected:
            messagebox.showwarning(
                "Kolumny Watchlisty",
                "Wybierz co najmniej jedną widoczną kolumnę.",
                parent=self,
            )
            return
        self.result = selected
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def show(self):
        self.grab_set()
        self.wait_window()
        return self.result
