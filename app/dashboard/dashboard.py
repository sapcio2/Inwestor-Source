"""
Centrum Dowodzenia
==================

Główny ekran Inwestora 4.0.

Dashboard składa niezależne widgety w jeden widok.
Nie zawiera logiki biznesowej.
"""

from tkinter import ttk

from app.dashboard.widgets.status_widget import StatusWidget
from app.dashboard.widgets.portfolio_widget import PortfolioWidget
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
        self.rowconfigure(2, weight=1)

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
            pady=(0, 12),
        )

        self.widgets_grid = ttk.Frame(self)
        self.widgets_grid.grid(
            row=2,
            column=0,
            sticky="nsew",
        )

        self.widgets_grid.columnconfigure(0, weight=1)
        self.widgets_grid.columnconfigure(1, weight=1)
        self.widgets_grid.rowconfigure(0, weight=1)

        self.left_column = ttk.Frame(self.widgets_grid)
        self.left_column.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 6),
        )

        self.right_column = ttk.Frame(self.widgets_grid)
        self.right_column.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(6, 0),
        )

        self.portfolio_widget = PortfolioWidget(
        self.left_column,
    )

        self.portfolio_widget.pack(
            fill="both",
            expand=True,
        )

        ttk.LabelFrame(
            self.right_column,
            text="Wydarzenia i ryzyko",
            padding=12,
        ).pack(
            fill="both",
            expand=True,
        )

    def refresh(self):
        """Odświeża wszystkie widgety Centrum Dowodzenia."""

        self.status_widget.refresh()
        self.portfolio_widget.refresh()
