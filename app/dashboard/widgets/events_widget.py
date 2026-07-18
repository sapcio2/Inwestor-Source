from datetime import datetime
import tkinter as tk
from tkinter import ttk

from app.core.services.events_service import events_service


def format_date(value: str) -> str:
    """Zamienia datę YYYY-MM-DD na DD.MM."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d.%m")
    except ValueError:
        return value


class EventsWidget(ttk.LabelFrame):
    """Prezentuje najbliższe wydarzenia w przewijanym panelu."""

    def __init__(self, parent):
        super().__init__(
            parent,
            text="📅 NAJBLIŻSZE WYDARZENIA",
            padding=10,
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            height=210,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.events_frame = ttk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.events_frame,
            anchor="nw",
        )

        self.canvas.configure(
            yscrollcommand=self.scrollbar.set,
        )

        self.canvas.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.scrollbar.grid(
            row=0,
            column=1,
            sticky="ns",
            padx=(6, 0),
        )

        self.events_frame.bind(
            "<Configure>",
            self._update_scrollregion,
        )

        self.canvas.bind(
            "<Configure>",
            self._resize_content,
        )

        self.canvas.bind(
            "<Enter>",
            self._bind_mousewheel,
        )

        self.canvas.bind(
            "<Leave>",
            self._unbind_mousewheel,
        )

        self.refresh()

    def _update_scrollregion(self, _event=None):
        """Aktualizuje obszar przewijania."""
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all"),
        )

    def _resize_content(self, event):
        """Dopasowuje szerokość zawartości do szerokości panelu."""
        self.canvas.itemconfigure(
            self.canvas_window,
            width=event.width,
        )

    def _bind_mousewheel(self, _event=None):
        """Włącza przewijanie kółkiem myszy nad panelem."""
        self.canvas.bind_all(
            "<MouseWheel>",
            self._on_mousewheel,
        )
        self.canvas.bind_all(
            "<Button-4>",
            self._on_mousewheel_linux_up,
        )
        self.canvas.bind_all(
            "<Button-5>",
            self._on_mousewheel_linux_down,
        )

    def _unbind_mousewheel(self, _event=None):
        """Wyłącza przechwytywanie kółka poza panelem."""
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(
            int(-event.delta / 120),
            "units",
        )

    def _on_mousewheel_linux_up(self, _event):
        self.canvas.yview_scroll(-1, "units")

    def _on_mousewheel_linux_down(self, _event):
        self.canvas.yview_scroll(1, "units")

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
                padx=8,
                pady=8,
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
                padding=(8, 7),
            )
            event_frame.grid(
                row=row_number,
                column=0,
                sticky="ew",
            )
            event_frame.columnconfigure(0, weight=1)

            header = (
                f"{marker} {format_date(event.event_date)}  "
                f"{event.ticker} — {days_text}"
            )

            ttk.Label(
                event_frame,
                text=header,
                font=("Segoe UI", 10, "bold"),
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
                font=("Segoe UI", 9),
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(3, 0),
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

        self.canvas.yview_moveto(0)
        self._update_scrollregion()
