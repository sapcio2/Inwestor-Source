"""
Centrum Dowodzenia
==================

Główny ekran Inwestora 4.0.

Dashboard składa niezależne widgety w jeden widok.
Nie zawiera logiki biznesowej.
"""

from tkinter import ttk

from app.dashboard.widgets.status_widget import StatusWidget
from app.intelligence.priority_engine import PriorityEngine


class DashboardFrame(ttk.Frame):
    """Kontener widgetów Centrum Dowodzenia."""

    def __init__(
        self,
        parent,
        priority_engine: PriorityEngine | None = None,
    ):
        super().__init__(parent, padding=16)

        self.priority_engine = priority_engine or PriorityEngine()

        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)

        ttk.Label(
            self,
            text="CENTRUM DOWODZENIA",
            style="Title.TLabel",
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 12),
        )

        self.status_widget = StatusWidget(
            self,
            priority_engine=self.priority_engine,
        )
        self.status_widget.grid(
            row=1,
            column=0,
            sticky="ew",
        )

    def refresh(self):
        """Odświeża wszystkie widgety Centrum Dowodzenia."""

        self.status_widget.refresh()
