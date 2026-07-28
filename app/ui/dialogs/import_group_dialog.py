"""Okno wyboru grupy importowanej do Watchlisty.

RC1.27.1b.2
------------

Grupy są prezentowane w dwupoziomowym drzewku:
- GPW,
- USA,
- Pozostałe.

Każda konkretna grupa otrzymuje ikonę oraz dynamiczny licznik
instrumentów pobrany z rejestru grup Watchlisty.

Nagłówki kategorii służą wyłącznie do organizacji listy.
Do importu można wybrać wyłącznie konkretną grupę.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Iterable
from tkinter import messagebox, ttk

from app.data.watchlist_groups import get_group


class ImportGroupDialog(tk.Toplevel):
    """Modalne okno wyboru grupy Watchlisty."""

    GPW_GROUPS = (
        "WIG20",
        "mWIG40",
        "sWIG80",
    )

    USA_GROUPS = (
        "Technology",
        "Dividend",
        "S&P500",
        "NASDAQ100",
    )

    CATEGORY_ORDER = (
        "GPW",
        "USA",
        "Pozostałe",
    )

    INDEX_GROUPS = (
        "WIG20",
        "mWIG40",
        "sWIG80",
        "S&P500",
        "NASDAQ100",
    )

    GROUP_ICONS = {
        "Technology": "💻",
        "Dividend": "💰",
    }

    def __init__(
        self,
        parent,
        *,
        groups: Iterable[str] = (),
    ) -> None:
        super().__init__(parent)

        self.result: str | None = None
        self._groups = self._normalized_values(groups)
        self._group_categories = self._categorize_groups(
            self._groups,
        )
        self._first_group_item: str | None = None

        self.title("Importuj grupę do Watchlisty")
        self.resizable(False, False)
        self.transient(parent)

        self.tree: ttk.Treeview
        self.import_button: ttk.Button

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        self.update_idletasks()
        self._center_over_parent(parent)

    @staticmethod
    def _normalized_values(
        values: Iterable[str],
    ) -> tuple[str, ...]:
        """Czyści, usuwa duplikaty i zachowuje kolejność grup."""

        normalized: list[str] = []
        seen: set[str] = set()

        for value in values:
            text = str(value).strip()

            if not text:
                continue

            key = text.casefold()

            if key in seen:
                continue

            seen.add(key)
            normalized.append(text)

        return tuple(normalized)

    @classmethod
    def _category_for_group(
        cls,
        group_name: str,
    ) -> str:
        """Zwraca kategorię prezentacyjną wskazanej grupy."""

        normalized = str(group_name).strip().casefold()

        if normalized in {
            name.casefold()
            for name in cls.GPW_GROUPS
        }:
            return "GPW"

        if normalized in {
            name.casefold()
            for name in cls.USA_GROUPS
        }:
            return "USA"

        return "Pozostałe"

    @classmethod
    def _categorize_groups(
        cls,
        groups: Iterable[str],
    ) -> tuple[tuple[str, tuple[str, ...]], ...]:
        """Buduje uporządkowaną, dwupoziomową strukturę grup."""

        buckets = {
            category: []
            for category in cls.CATEGORY_ORDER
        }

        for group_name in cls._normalized_values(groups):
            category = cls._category_for_group(group_name)
            buckets[category].append(group_name)

        return tuple(
            (
                category,
                tuple(buckets[category]),
            )
            for category in cls.CATEGORY_ORDER
            if buckets[category]
        )

    @classmethod
    def _group_icon(
        cls,
        group_name: str,
    ) -> str:
        """Zwraca ikonę odpowiadającą rodzajowi grupy."""

        normalized = str(group_name).strip().casefold()

        if normalized in {
            name.casefold()
            for name in cls.INDEX_GROUPS
        }:
            return "📈"

        for name, icon in cls.GROUP_ICONS.items():
            if normalized == name.casefold():
                return icon

        return "📁"

    @staticmethod
    def _group_company_count(
        group_name: str,
    ) -> int | None:
        """Zwraca dynamiczną liczbę instrumentów w grupie."""

        try:
            definition = get_group(group_name)
        except (TypeError, ValueError):
            return None

        companies = getattr(definition, "companies", None)

        if companies is None:
            return None

        try:
            return len(companies)
        except TypeError:
            return None

    @classmethod
    def _group_label(
        cls,
        group_name: str,
        company_count: int | None,
    ) -> str:
        """Buduje czytelną etykietę grupy z ikoną i licznikiem."""

        icon = cls._group_icon(group_name)
        normalized_name = str(group_name).strip()

        if company_count is None:
            return f"{icon} {normalized_name}"

        return f"{icon} {normalized_name} ({company_count})"

    def _build(self) -> None:
        container = ttk.Frame(
            self,
            padding=16,
        )
        container.pack(
            fill="both",
            expand=True,
        )

        ttk.Label(
            container,
            text="Wybierz grupę do importu:",
        ).pack(
            anchor="w",
            pady=(0, 8),
        )

        tree_frame = ttk.Frame(container)
        tree_frame.pack(
            fill="both",
            expand=True,
        )

        self.tree = ttk.Treeview(
            tree_frame,
            show="tree",
            selectmode="browse",
            height=11,
        )
        self.tree.column(
            "#0",
            width=330,
            minwidth=280,
            stretch=True,
        )

        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.tree.yview,
        )
        self.tree.configure(
            yscrollcommand=scrollbar.set,
        )

        self.tree.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
        )

        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree.tag_configure(
            "category",
            font=("TkDefaultFont", 10, "bold"),
        )

        self._populate_tree()

        self.tree.bind(
            "<<TreeviewSelect>>",
            self._on_selection_changed,
        )
        self.tree.bind(
            "<Double-1>",
            self._on_double_click,
        )
        self.tree.bind(
            "<Return>",
            self._on_return,
        )

        buttons = ttk.Frame(container)
        buttons.pack(
            fill="x",
            pady=(14, 0),
        )

        ttk.Button(
            buttons,
            text="Anuluj",
            command=self._cancel,
        ).pack(side="right")

        self.import_button = ttk.Button(
            buttons,
            text="Importuj",
            command=self._accept,
            state="disabled",
        )
        self.import_button.pack(
            side="right",
            padx=(0, 8),
        )

        if self._groups:
            self.after_idle(self._select_first_group)
        else:
            self.after_idle(
                self._show_no_groups_warning,
            )

    def _populate_tree(self) -> None:
        for category, group_names in self._group_categories:
            category_id = self.tree.insert(
                "",
                "end",
                text=self._category_label(category),
                open=True,
                tags=("category",),
            )

            for group_name in group_names:
                company_count = self._group_company_count(
                    group_name,
                )
                item_id = self.tree.insert(
                    category_id,
                    "end",
                    text=self._group_label(
                        group_name,
                        company_count,
                    ),
                    values=(group_name,),
                )

                if self._first_group_item is None:
                    self._first_group_item = item_id

    def _select_first_group(self) -> None:
        """Zaznacza pierwszą dostępną grupę i aktywuje import."""

        item_id = self._first_group_item

        if item_id is None or not self.tree.exists(item_id):
            return

        self.tree.selection_set(item_id)
        self.tree.focus(item_id)
        self.tree.see(item_id)
        self._on_selection_changed()
        self.tree.focus_set()

    @staticmethod
    def _category_label(category: str) -> str:
        labels = {
            "GPW": "🇵🇱 GPW",
            "USA": "🇺🇸 USA",
            "Pozostałe": "📁 Pozostałe",
        }
        return labels.get(category, category)

    def _selected_group(self) -> str | None:
        selection = self.tree.selection()

        if not selection:
            return None

        item_id = selection[0]

        if self.tree.parent(item_id) == "":
            return None

        values = self.tree.item(
            item_id,
            "values",
        )

        if not values:
            return None

        normalized = str(values[0]).strip()

        if normalized not in self._groups:
            return None

        return normalized

    def _on_selection_changed(self, _event=None) -> None:
        state = (
            "normal"
            if self._selected_group() is not None
            else "disabled"
        )
        self.import_button.configure(state=state)

    def _on_double_click(self, _event=None) -> None:
        if self._selected_group() is not None:
            self._accept()

    def _on_return(self, _event=None) -> str:
        if self._selected_group() is not None:
            self._accept()

        return "break"

    def _show_no_groups_warning(self) -> None:
        messagebox.showwarning(
            "Brak grup",
            "Brak dostępnych grup do importu.",
            parent=self,
        )
        self._cancel()

    def _accept(self) -> None:
        group_name = self._selected_group()

        if group_name is None:
            messagebox.showwarning(
                "Brak wyboru",
                "Wybierz konkretną grupę z listy.",
                parent=self,
            )
            return

        self.result = group_name
        self.destroy()

    def _cancel(self) -> None:
        self.result = None
        self.destroy()

    def show(self) -> str | None:
        """Wyświetla okno modalnie i zwraca wybraną grupę."""

        self.grab_set()
        self.focus_set()
        self.wait_window()
        return self.result

    def _center_over_parent(self, parent) -> None:
        width = max(self.winfo_reqwidth(), 390)
        height = max(self.winfo_reqheight(), 330)

        try:
            parent.update_idletasks()
            x = (
                parent.winfo_rootx()
                + (parent.winfo_width() - width) // 2
            )
            y = (
                parent.winfo_rooty()
                + (parent.winfo_height() - height) // 2
            )
        except tk.TclError:
            x = self.winfo_screenwidth() // 2 - width // 2
            y = self.winfo_screenheight() // 2 - height // 2

        self.geometry(
            f"{width}x{height}+{max(x, 0)}+{max(y, 0)}"
        )
