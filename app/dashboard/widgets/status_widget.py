"""
Status Widget
=============

Pierwszy widget Centrum Dowodzenia Inwestora 4.0.

Widget odpowiada wyłącznie za prezentację danych
otrzymanych z Priority Engine.
"""

import tkinter as tk
from tkinter import ttk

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
            padding=12,
        )

        self.priority_engine = priority_engine or PriorityEngine()

        self.status_var = tk.StringVar()
        self.message_var = tk.StringVar()

        self._build()
        self.refresh()

    def _build(self):
        ttk.Label(
            self,
            textvariable=self.status_var,
            style="Title.TLabel",
        ).pack(anchor="w")

        ttk.Label(
            self,
            textvariable=self.message_var,
            wraplength=700,
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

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
        else:
            self.status_var.set("⚠ Wymaga uwagi")

        self.message_var.set(message)
