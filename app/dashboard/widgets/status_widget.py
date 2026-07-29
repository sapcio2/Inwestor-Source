""" Status Widget =============

Pierwszy widget Centrum Dowodzenia Inwestora 4.0.

Widget odpowiada wyłącznie za prezentację danych
otrzymanych z Priority Engine.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.intelligence.priority_engine import PriorityEngine
from app.intelligence.status_item import DashboardStatus, StatusItem

if TYPE_CHECKING:
    from app.intelligence.dashboard_intelligence import DashboardData


class StatusWidget(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """Widget prezentujący Status Dnia."""

    _LEVEL_ICONS = {
        "CRITICAL": "⛔",
        "WARNING": "⚠",
        "INFO": "ℹ",
        "OK": "✓",
    }

    def __init__(
        self,
        parent,
        priority_engine: PriorityEngine | None = None,
    ):
        self._set_dashboard_theme()

        super().__init__(
            parent,
            text="Status dnia",
            padding=self.spacing.panel,
        )

        self.priority_engine = priority_engine or PriorityEngine()
        self._last_result: DashboardStatus | None = None

        self.status_var = tk.StringVar()
        self.message_var = tk.StringVar()
        self.details_var = tk.StringVar()

        self._build()
        self.refresh()

    def _build(self):
        self.status_label = ttk.Label(
            self,
            textvariable=self.status_var,
            font=self.fonts.ticker,
            justify="left",
            anchor="w",
        )
        self.status_label.pack(
            fill="x",
            anchor="w",
        )

        self.message_label = ttk.Label(
            self,
            textvariable=self.message_var,
            font=self.fonts.body,
            justify="left",
            anchor="w",
        )
        self.message_label.pack(
            fill="x",
            anchor="w",
            pady=self.spacing.block_bottom,
        )

        self.details_label = ttk.Label(
            self,
            textvariable=self.details_var,
            font=self.fonts.body,
            justify="left",
            anchor="w",
        )
        self.details_label.pack(
            fill="x",
            anchor="w",
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

    def _update_wraplength(self, event):
        """Dopasowuje zawijanie tekstu do szerokości panelu."""

        text_width = max(event.width - (self.spacing.panel * 2), 160)

        self.status_label.configure(
            wraplength=text_width,
        )

        self.message_label.configure(
            wraplength=text_width,
        )

        self.details_label.configure(
            wraplength=text_width,
        )

    def on_theme_changed(self, mode: str) -> None:
        """Aktualizuje wygląd bez ponownego pobierania danych."""

        self._set_dashboard_theme(mode)

        self.configure(
            padding=self.spacing.panel,
        )
        self.status_label.configure(
            font=self.fonts.ticker,
        )
        self.message_label.configure(
            font=self.fonts.body,
        )
        self.details_label.configure(
            font=self.fonts.body,
        )

        if self._last_result is not None:
            self._render_status(self._last_result)

    @classmethod
    def _format_item(cls, item: StatusItem) -> str:
        """Buduje czytelny, dwuwierszowy opis pojedynczego statusu."""

        icon = cls._LEVEL_ICONS.get(item.level, "•")

        if item.title == "Status dnia":
            return item.message

        return (
            f"{icon} {item.title}\n"
            f"   {item.message}"
        )

    def _render_status(
        self,
        result: DashboardStatus | None,
    ) -> None:
        """Prezentuje przekazany status dnia."""

        if result is None:
            status = "UNKNOWN"
            message = "Brak informacji o statusie dnia."
        else:
            status = result.status
            message = result.message

        if status == "OK":
            self.status_var.set("✓ Wszystko w porządku")
            self.status_label.configure(
                foreground=self.status_colors.ok_fg,
            )
        elif status == "CRITICAL":
            self.status_var.set("⛔ Wymaga pilnej uwagi")
            self.status_label.configure(
                foreground=self.status_colors.critical_fg,
            )
        else:
            self.status_var.set("⚠ Wymaga uwagi")
            self.status_label.configure(
                foreground=self.status_colors.attention_fg,
            )

        self.message_var.set(message)

        items = () if result is None else result.items
        details = "\n\n".join(
            self._format_item(item)
            for item in items[:3]
        )
        self.details_var.set(details)

    def refresh(
        self,
        data: DashboardData | None = None,
    ) -> None:
        """
        Odświeża dane prezentowane przez widget.

        Jeśli przekazano DashboardData, widget korzysta ze wspólnego
        modelu Dashboardu. Bez argumentu zachowuje dotychczasowy,
        samodzielny sposób pobierania danych.
        """

        if data is None:
            result = self.priority_engine.build_status()
        else:
            result = data.status

        self._last_result = result
        self._render_status(result)
