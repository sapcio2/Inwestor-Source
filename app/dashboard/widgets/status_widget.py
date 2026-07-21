""" Status Widget =============

Pierwszy widget Centrum Dowodzenia Inwestora 4.0.

Widget odpowiada wyłącznie za prezentację danych
otrzymanych z Priority Engine.
"""

import tkinter as tk
from tkinter import ttk

from app.dashboard.theme import LIGHT_DASHBOARD_THEME
from app.intelligence.priority_engine import PriorityEngine


class StatusWidget(ttk.LabelFrame):
    """Widget prezentujący Status Dnia."""

    def __init__(
        self,
        parent,
        priority_engine: PriorityEngine | None = None,
    ):
        super().__init__(
            parent,
            text="Status dnia",
            padding=LIGHT_DASHBOARD_THEME.spacing.panel,
        )

        self.priority_engine = priority_engine or PriorityEngine()

        self.theme = LIGHT_DASHBOARD_THEME
        self.fonts = self.theme.fonts
        self.spacing = self.theme.spacing
        self.status_colors = self.theme.status


        self.status_var = tk.StringVar()
        self.message_var = tk.StringVar()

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

    def refresh(self):
        """Odświeża dane prezentowane przez widget."""

        result = self.priority_engine.build_status()

        status = result.get("status", "UNKNOWN")
        message = result.get(
            "message",
            "Brak informacji o statusie dnia.",
        )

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
