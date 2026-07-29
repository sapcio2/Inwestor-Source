"""Okno podglądu synchronizacji gotowej grupy Watchlisty.

RC1.27.2c.1
------------

Dialog prezentuje niemodyfikujący bazę wynik ``SyncPreview``.
Użytkownik może zaakceptować import albo anulować operację.

W tym etapie okno jest celowo proste:
- trzy sekcje statusów,
- liczniki,
- lista instrumentów,
- przyciski Importuj i Anuluj.

Samo wykonanie importu pozostaje odpowiedzialnością ``MainWindow``.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Iterable
from tkinter import ttk

from app.core.services.watchlist_group_sync_service import (
    SyncCompany,
    SyncPreview,
)


class WatchlistSyncPreviewDialog(tk.Toplevel):
    """Modalny podgląd zmian przed importem grupy Watchlisty."""

    SECTION_DEFINITIONS = (
        (
            "to_add",
            "Do dodania",
            "Brak nowych instrumentów.",
        ),
        (
            "to_update",
            "Do aktualizacji",
            "Brak instrumentów wymagających aktualizacji.",
        ),
        (
            "already_present",
            "Bez zmian",
            "Brak instrumentów już zgodnych z grupą.",
        ),
    )

    FIELD_LABELS = {
        "name": "nazwa",
        "market": "rynek",
        "currency": "waluta",
        "sector": "sektor",
        "group_name": "grupa",
    }

    def __init__(
        self,
        parent,
        *,
        preview: SyncPreview,
    ) -> None:
        super().__init__(parent)

        self.preview = preview
        self.result = False

        self.title(
            f"Podgląd synchronizacji — {preview.group_name}"
        )
        self.geometry("760x620")
        self.minsize(660, 500)
        self.transient(parent)

        self.summary_label: ttk.Label
        self.notebook: ttk.Notebook
        self.import_button: ttk.Button
        self.cancel_button: ttk.Button

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        self.update_idletasks()
        self._center_over_parent(parent)

    @staticmethod
    def _summary_text(preview: SyncPreview) -> str:
        """Buduje krótki opis liczbowy podglądu."""

        return (
            f"Grupa: {preview.group_name}    "
            f"Razem: {preview.total}    "
            f"Do dodania: {preview.added}    "
            f"Do aktualizacji: {preview.updated}    "
            f"Bez zmian: {preview.unchanged}"
        )

    @classmethod
    def _changed_fields_text(
        cls,
        changed_fields: Iterable[str],
    ) -> str:
        """Zwraca czytelne polskie nazwy zmienianych pól."""

        labels = tuple(
            cls.FIELD_LABELS.get(field, str(field))
            for field in changed_fields
        )

        if not labels:
            return "—"

        return ", ".join(labels)

    @classmethod
    def _company_values(
        cls,
        company: SyncCompany,
    ) -> tuple[str, str, str, str, str]:
        """Mapuje model spółki na wartości wiersza tabeli."""

        return (
            company.ticker,
            company.name,
            company.market,
            company.currency,
            cls._changed_fields_text(
                company.changed_fields,
            ),
        )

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
            text="Podgląd zmian przed importem",
            font=("TkDefaultFont", 12, "bold"),
        ).pack(
            anchor="w",
        )

        self.summary_label = ttk.Label(
            container,
            text=self._summary_text(self.preview),
            wraplength=700,
            justify="left",
        )
        self.summary_label.pack(
            anchor="w",
            fill="x",
            pady=(6, 12),
        )

        self.notebook = ttk.Notebook(container)
        self.notebook.pack(
            fill="both",
            expand=True,
        )

        for attribute, title, empty_text in self.SECTION_DEFINITIONS:
            companies = getattr(
                self.preview,
                attribute,
            )
            self._add_section(
                title=title,
                companies=companies,
                empty_text=empty_text,
            )

        buttons = ttk.Frame(container)
        buttons.pack(
            fill="x",
            pady=(14, 0),
        )

        self.cancel_button = ttk.Button(
            buttons,
            text="Anuluj",
            command=self._cancel,
        )
        self.cancel_button.pack(side="right")

        self.import_button = ttk.Button(
            buttons,
            text="Importuj",
            command=self._accept,
        )
        self.import_button.pack(
            side="right",
            padx=(0, 8),
        )

        self.import_button.focus_set()

    def _add_section(
        self,
        *,
        title: str,
        companies: Iterable[SyncCompany],
        empty_text: str,
    ) -> None:
        company_items = tuple(companies)

        frame = ttk.Frame(
            self.notebook,
            padding=8,
        )
        self.notebook.add(
            frame,
            text=f"{title} ({len(company_items)})",
        )

        if not company_items:
            ttk.Label(
                frame,
                text=empty_text,
            ).pack(
                anchor="w",
                padx=4,
                pady=8,
            )
            return

        tree_frame = ttk.Frame(frame)
        tree_frame.pack(
            fill="both",
            expand=True,
        )

        columns = (
            "ticker",
            "name",
            "market",
            "currency",
            "changes",
        )

        tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        headings = {
            "ticker": "Ticker",
            "name": "Nazwa",
            "market": "Rynek",
            "currency": "Waluta",
            "changes": "Zmiany",
        }

        widths = {
            "ticker": 90,
            "name": 250,
            "market": 90,
            "currency": 80,
            "changes": 150,
        }

        anchors = {
            "ticker": "center",
            "name": "w",
            "market": "center",
            "currency": "center",
            "changes": "w",
        }

        for column in columns:
            tree.heading(
                column,
                text=headings[column],
            )
            tree.column(
                column,
                width=widths[column],
                minwidth=70,
                anchor=anchors[column],
                stretch=(column in {"name", "changes"}),
            )

        vertical_scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=tree.yview,
        )
        horizontal_scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="horizontal",
            command=tree.xview,
        )

        tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set,
        )

        tree.grid(
            row=0,
            column=0,
            sticky="nsew",
        )
        vertical_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
        )
        horizontal_scrollbar.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        for company in company_items:
            tree.insert(
                "",
                "end",
                values=self._company_values(company),
            )

    def _accept(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()

    def show(self) -> bool:
        """Pokazuje modalne okno i zwraca decyzję użytkownika."""

        self.grab_set()
        self.wait_window()
        return self.result

    def _center_over_parent(self, parent) -> None:
        """Ustawia dialog centralnie względem okna nadrzędnego."""

        try:
            parent.update_idletasks()

            parent_x = parent.winfo_rootx()
            parent_y = parent.winfo_rooty()
            parent_width = parent.winfo_width()
            parent_height = parent.winfo_height()

            width = self.winfo_width()
            height = self.winfo_height()

            x = parent_x + max(
                0,
                (parent_width - width) // 2,
            )
            y = parent_y + max(
                0,
                (parent_height - height) // 2,
            )

            self.geometry(f"+{x}+{y}")
        except tk.TclError:
            return
