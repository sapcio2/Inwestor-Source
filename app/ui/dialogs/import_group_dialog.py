"""Okno wyboru gotowej grupy Watchlisty."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Iterable


class ImportGroupDialog(tk.Toplevel):
    """Modalne okno wyboru grupy do importu."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        groups: Iterable[str] = (),
    ) -> None:
        super().__init__(parent)

        self.result: str | None = None
        self._groups = self._normalized_values(groups)

        self.title("Import grupy Watchlisty")
        self.resizable(False, False)
        self.transient(parent)

        initial_group = self._groups[0] if self._groups else ""
        self.group_var = tk.StringVar(value=initial_group)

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

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=16)
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)

        ttk.Label(
            container,
            text="Wybierz gotową grupę spółek do dodania "
                 "do Watchlisty.",
            wraplength=340,
            justify="left",
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        selection_frame = ttk.LabelFrame(
            container,
            text="Dostępne grupy",
            padding=10,
        )
        selection_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(14, 0),
        )
        selection_frame.columnconfigure(1, weight=1)

        ttk.Label(
            selection_frame,
            text="Grupa:",
        ).grid(
            row=0,
            column=0,
            sticky="w",
            padx=(0, 12),
        )

        self.group_combo = ttk.Combobox(
            selection_frame,
            textvariable=self.group_var,
            values=self._groups,
            state="readonly",
            width=28,
        )
        self.group_combo.grid(
            row=0,
            column=1,
            sticky="ew",
        )

        if not self._groups:
            self.group_combo.configure(state="disabled")

        button_frame = ttk.Frame(container)
        button_frame.grid(
            row=2,
            column=0,
            sticky="e",
            pady=(16, 0),
        )

        self.import_button = ttk.Button(
            button_frame,
            text="Importuj",
            command=self._accept,
        )
        self.import_button.pack(side="left")

        if not self._groups:
            self.import_button.configure(state="disabled")

        ttk.Button(
            button_frame,
            text="Anuluj",
            command=self._cancel,
        ).pack(side="left", padx=(8, 0))

        self.bind("<Return>", lambda _event: self._accept())
        self.bind("<Escape>", lambda _event: self._cancel())
        self.protocol("WM_DELETE_WINDOW", self._cancel)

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

        if self._groups:
            self.group_combo.focus_set()
        else:
            self.after_idle(self._show_no_groups_warning)

    def _show_no_groups_warning(self) -> None:
        messagebox.showwarning(
            "Import grupy",
            "Brak dostępnych grup do importu.",
            parent=self,
        )

    def _accept(self) -> None:
        group_name = self.group_var.get().strip()

        if not group_name:
            messagebox.showwarning(
                "Import grupy",
                "Wybierz grupę do importu.",
                parent=self,
            )
            return

        if group_name not in self._groups:
            messagebox.showerror(
                "Import grupy",
                "Wybrana grupa nie jest dostępna.",
                parent=self,
            )
            return

        self.result = group_name
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def show(self) -> str | None:
        """Czeka na zamknięcie dialogu i zwraca nazwę grupy."""

        self.wait_window()
        return self.result
