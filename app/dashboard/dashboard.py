"""
Centrum Dowodzenia
==================

Główny ekran Inwestora 4.0.

Dashboard składa niezależne widgety w jeden widok.
Nie zawiera logiki biznesowej.
"""

from tkinter import ttk

from app.dashboard.widgets.central_decision_panel import CentralDecisionPanel
from app.dashboard.widgets.events_widget import EventsWidget
from app.dashboard.widgets.decision_widget import DecisionWidget
from app.dashboard.widgets.portfolio_widget import PortfolioWidget
from app.dashboard.widgets.purchase_widget import PurchaseWidget
from app.dashboard.widgets.status_widget import StatusWidget
from app.intelligence.dashboard_intelligence import (
    dashboard_intelligence,
)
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
        self.rowconfigure(1, weight=1)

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

        self.widgets_grid = ttk.Frame(self)
        self.widgets_grid.grid(
            row=1,
            column=0,
            sticky="nsew",
        )

        self.widgets_grid.rowconfigure(0, weight=1)

        # Lewa kolumna: Status dnia i Portfel
        self.widgets_grid.columnconfigure(
            0,
            weight=10,
            uniform="dashboard_columns",
        )

        # Środkowa kolumna: Rekomendacja dnia
        self.widgets_grid.columnconfigure(
            1,
            weight=11,
            uniform="dashboard_columns",
        )

        # Prawa kolumna: Najbliższe wydarzenia
        self.widgets_grid.columnconfigure(
            2,
            weight=13,
            uniform="dashboard_columns",
        )

        self.left_column = ttk.Frame(self.widgets_grid)
        self.left_column.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 6),
        )

        self.middle_column = ttk.Frame(self.widgets_grid)
        self.middle_column.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=6,
        )

        self.right_column = ttk.Frame(self.widgets_grid)
        self.right_column.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=(6, 0),
        )

        self.status_widget = StatusWidget(
            self.left_column,
            priority_engine=self.priority_engine,
        )
        self.status_widget.pack(
            fill="x",
            pady=(0, 12),
        )

        self.portfolio_widget = PortfolioWidget(
            self.left_column,
        )
        self.portfolio_widget.pack(
            fill="both",
            expand=True,
        )

        self.central_decision_panel = CentralDecisionPanel(
            self.middle_column,
        )
        self.central_decision_panel.pack(
            fill="x",
            expand=False,
        )

        self.decision_widget = DecisionWidget(
            self.middle_column,
        )
        self.decision_widget.pack(
            fill="both",
            expand=True,
            pady=(12, 0),
        )

        self.purchase_widget = PurchaseWidget(
            self.right_column,
        )
        self.purchase_widget.pack(
            fill="x",
            expand=False,
            pady=(0, 12),
        )

        self.events_widget = EventsWidget(
            self.right_column,
        )
        self.events_widget.pack(
            fill="both",
            expand=True,
        )

    def on_theme_changed(self, mode: str) -> None:
        """Przekazuje zmianę motywu widgetom Dashboardu."""

        for widget in (
            self.status_widget,
            self.central_decision_panel,
            self.decision_widget,
            self.portfolio_widget,
            self.purchase_widget,
            self.events_widget,
        ):
            theme_hook = getattr(
                widget,
                "on_theme_changed",
                None,
            )

            if callable(theme_hook):
                theme_hook(mode)

    def refresh(
        self,
        *,
        force_refresh: bool = False,
    ):
        """Odświeża wszystkie widgety Centrum Dowodzenia."""

        dashboard_data = dashboard_intelligence.build(
            force_refresh=force_refresh,
        )

        self.status_widget.refresh(dashboard_data)
        self.portfolio_widget.refresh(dashboard_data)
        self.central_decision_panel.refresh(dashboard_data)
        self.purchase_widget.refresh(dashboard_data)

        self.decision_widget.refresh(dashboard_data)
        self.events_widget.refresh(dashboard_data)
