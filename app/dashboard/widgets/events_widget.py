from tkinter import ttk

from app.core.services.events_service import events_service
from app.dashboard.formatters import format_date_short
from app.dashboard.theme import LIGHT_DASHBOARD_THEME
from app.dashboard.widgets.scrollable_frame import ScrollableFrame


THEME = LIGHT_DASHBOARD_THEME


class EventsWidget(ttk.LabelFrame):
    """Prezentuje najbliższe wydarzenia w przewijanym panelu."""

    def __init__(self, parent):
        super().__init__(
            parent,
            text="📅 NAJBLIŻSZE WYDARZENIA",
            padding=THEME.spacing.panel,
        )

        self.theme = THEME
        self.fonts = self.theme.fonts
        self.spacing = self.theme.spacing
        self.layout = self.theme.layout

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.scrollable = ScrollableFrame(
            self,
            canvas_height=self.layout.purchase_canvas_height - 90,
        )
        self.scrollable.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        # Aliasy zachowują prostą i czytelną logikę refresh().
        self.canvas = self.scrollable.canvas
        self.events_frame = self.scrollable.content

        self.refresh()

    def refresh(self):
        """Odświeża listę najbliższych wydarzeń."""
        for widget in self.events_frame.winfo_children():
            widget.destroy()

        events = events_service.get_upcoming_events(
            limit=20,
            days_to=60,
            holdings_only=False,
        )

        if not events:
            ttk.Label(
                self.events_frame,
                text="Brak wydarzeń w ciągu najbliższych 60 dni.",
                anchor="w",
            ).grid(
                row=0,
                column=0,
                sticky="ew",
                padx=self.spacing.card_x,
                pady=self.spacing.card_y,
            )
            return

        self.events_frame.columnconfigure(0, weight=1)

        for row_number, event in enumerate(events):
            if event.in_portfolio:
                marker = "💼"
            else:
                marker = "○"

            if event.days == 0:
                days_text = "DZISIAJ"
            elif event.days == 1:
                days_text = "JUTRO"
            else:
                days_text = f"za {event.days} dni"

            event_frame = ttk.Frame(
                self.events_frame,
                padding=(
                    self.spacing.card_x,
                    self.spacing.card_y,
                ),
            )
            event_frame.grid(
                row=row_number,
                column=0,
                sticky="ew",
            )
            event_frame.columnconfigure(0, weight=1)

            header = (
                f"{marker} {format_date_short(event.event_date)}  "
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
                company_text = f"{event.company_name} • "

            ttk.Label(
                event_frame,
                text=f"{company_text}{event.event_type}",
                font=self.fonts.body,
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(self.spacing.badge_y, 0),
            )

            if row_number < len(events) - 1:
                ttk.Separator(
                    self.events_frame,
                    orient="horizontal",
                ).grid(
                    row=row_number,
                    column=0,
                    sticky="sew",
                )

        self.scrollable.scroll_to_top()
        self.scrollable.refresh_scrollregion()
