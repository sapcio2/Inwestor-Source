import tkinter as tk
from tkinter import ttk

from app.dashboard.formatters import format_date_short
from app.dashboard.widgets.scrollable_frame import ScrollableFrame
from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.intelligence.dashboard_intelligence import DashboardData


class EventsWidget(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """Prezentuje najbliższe wydarzenia w przewijanym panelu."""

    def __init__(self, parent):
        self._set_dashboard_theme()

        super().__init__(
            parent,
            text="📅 NAJBLIŻSZE WYDARZENIA",
            padding=self.spacing.panel,
        )

        self._last_events = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.scrollable = ScrollableFrame(
            self,
            canvas_height=(
                self.layout.purchase_canvas_height - 90
            ),
        )
        self.scrollable.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.canvas = self.scrollable.canvas
        self.events_frame = self.scrollable.content

        self._show_message(
            "Ładowanie wydarzeń…"
        )

    def on_theme_changed(self, mode: str) -> None:
        """Aktualizuje wygląd bez ponownego pobierania danych."""

        self._set_dashboard_theme(mode)

        self.configure(
            padding=self.spacing.panel,
        )

        self.scrollable.on_theme_changed(mode)

        if self._last_events is None:
            self._show_message(
                "Ładowanie wydarzeń…"
            )
        else:
            self._show_events(
                self._last_events
            )

    def refresh(
        self,
        dashboard_data: DashboardData,
    ) -> None:
        """Odświeża listę najbliższych wydarzeń."""

        self._last_events = list(
            dashboard_data.events
        )

        self._show_events(
            self._last_events
        )

    def _clear(self) -> None:
        """Usuwa poprzednią zawartość panelu."""

        for widget in self.events_frame.winfo_children():
            widget.destroy()

    def _show_message(self, text: str) -> None:
        """Wyświetla pojedynczy komunikat w panelu."""

        self._clear()

        ttk.Label(
            self.events_frame,
            text=text,
            anchor="w",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=self.spacing.card_x,
            pady=self.spacing.card_y,
        )

        self.events_frame.columnconfigure(
            0,
            weight=1,
        )

        self.scrollable.scroll_to_top()
        self.scrollable.refresh_scrollregion()

    def _show_events(self, events) -> None:
        """Renderuje wydarzenia z bieżącego cache."""

        self._clear()

        if not events:
            self._show_message(
                "Brak wydarzeń w ciągu najbliższych 60 dni."
            )
            return

        self.events_frame.columnconfigure(
            0,
            weight=1,
        )

        for row_number, event in enumerate(events):
            content_row = row_number * 2

            marker = (
                "💼"
                if event.in_portfolio
                else "○"
            )

            if event.days == 0:
                days_text = "DZISIAJ"
            elif event.days == 1:
                days_text = "JUTRO"
            else:
                days_text = (
                    f"za {event.days} dni"
                )

            event_frame = ttk.Frame(
                self.events_frame,
                padding=(
                    self.spacing.card_x,
                    self.spacing.card_y,
                ),
            )
            event_frame.grid(
                row=content_row,
                column=0,
                sticky="ew",
            )
            event_frame.columnconfigure(
                0,
                weight=1,
            )

            header = (
                f"{marker} "
                f"{format_date_short(event.event_date)}  "
                f"{event.ticker} — {days_text}"
            )

            ttk.Label(
                event_frame,
                text=header,
                font=self.fonts.section_title,
                anchor="w",
            ).grid(
                row=0,
                column=0,
                sticky="ew",
            )

            company_text = ""

            if (
                event.company_name
                and event.company_name != event.ticker
            ):
                company_text = (
                    f"{event.company_name} • "
                )

            ttk.Label(
                event_frame,
                text=(
                    f"{company_text}"
                    f"{event.event_type}"
                ),
                font=self.fonts.body,
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(
                    self.spacing.badge_y,
                    0,
                ),
            )

            if row_number < len(events) - 1:
                separator = tk.Frame(
                    self.events_frame,
                    height=1,
                    background=self.palette.separator,
                    borderwidth=0,
                    highlightthickness=0,
                )
                separator.grid(
                    row=content_row + 1,
                    column=0,
                    sticky="ew",
                    pady=self.spacing.tiny,
                )

        self.scrollable.scroll_to_top()
        self.scrollable.refresh_scrollregion()
