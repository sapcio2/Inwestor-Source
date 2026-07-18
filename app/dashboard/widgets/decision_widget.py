"""
Decision Widget
===============

Widget prezentujący najważniejsze decyzje inwestycyjne
na dashboardzie Inwestora 4.0.
"""

import tkinter as tk
from tkinter import ttk

from app.core.services.decision_service import decision_service


class DecisionWidget(ttk.LabelFrame):
    """Prezentuje przewijaną listę najważniejszych decyzji dnia."""

    def __init__(self, parent):
        super().__init__(
            parent,
            text="🎯 DECYZJE DNIA",
            padding=10,
        )

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            height=220,
        )

        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
        )

        self.content_frame = ttk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content_frame,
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

        self.content_frame.columnconfigure(0, weight=1)

        self.content_frame.bind(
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
        """Dopasowuje szerokość zawartości do panelu."""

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
        """Odświeża listę decyzji."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()

        decisions = decision_service.get_decisions(limit=15)

        if not decisions:
            ttk.Label(
                self.content_frame,
                text="Brak decyzji wymagających prezentacji.",
                anchor="w",
                justify="left",
            ).grid(
                row=0,
                column=0,
                sticky="ew",
                padx=4,
                pady=4,
            )
            return

        for row_number, decision in enumerate(decisions):
            icon, color = self._action_style(decision.action)

            item_frame = ttk.Frame(
                self.content_frame,
                padding=(4, 6),
            )
            item_frame.grid(
                row=row_number * 2,
                column=0,
                sticky="ew",
            )
            item_frame.columnconfigure(0, weight=1)

            badge_bg, badge_fg = self._badge_style(decision.action)

            badge_label = tk.Label(
                item_frame,
                text=f" {decision.action} ",
                font=("Segoe UI", 9, "bold"),
                background=badge_bg,
                foreground=badge_fg,
                padx=3,
                pady=1,
                borderwidth=0,
            )

            badge_label.grid(
                row=0,
                column=0,
                sticky="w",
                pady=(0, 4),
            )

            company_text = decision.ticker

            if (
                decision.company_name
                and decision.company_name != decision.ticker
            ):
                company_text = (
                    f"{decision.ticker} — {decision.company_name}"
                )

            ttk.Label(
                item_frame,
                text=company_text,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(3, 0),
            )

            reason_label = ttk.Label(
                item_frame,
                text=decision.reason,
                font=("Segoe UI", 9),
                anchor="w",
                justify="left",
            )
            reason_label.grid(
                row=2,
                column=0,
                sticky="ew",
                pady=(2, 0),
            )

            ttk.Label(
                item_frame,
                text=(
                    f"Ocena: {decision.score}  •  "
                    f"Pewność: {decision.confidence}%"
                ),
                font=("Segoe UI", 8),
                anchor="w",
            ).grid(
                row=3,
                column=0,
                sticky="ew",
                pady=(2, 0),
            )

            item_frame.bind(
                "<Configure>",
                lambda event, label=reason_label: (
                    label.configure(
                        wraplength=max(event.width - 12, 160)
                    )
                ),
            )

            if row_number < len(decisions) - 1:
                ttk.Separator(
                    self.content_frame,
                    orient="horizontal",
                ).grid(
                    row=row_number * 2 + 1,
                    column=0,
                    sticky="ew",
                    pady=2,
                )

        self.canvas.yview_moveto(0)
        self._update_scrollregion()

    @staticmethod
    def _action_style(action: str) -> tuple[str, str]:
        """Zwraca ikonę i kolor właściwy dla decyzji."""

        styles = {
            "DOKUPUJ ZGODNIE Z PLANEM": ("🟢", "#0A8F3D"),
            "TRZYMAJ": ("✓", "#0A8F3D"),
            "OBSERWUJ": ("🟡", "#B26A00"),
            "NIE ZWIĘKSZAJ": ("🔴", "#C62828"),
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": ("🔴", "#C62828"),
        }

        return styles.get(
            action,
            ("ℹ", "#1565C0"),
        )
    @staticmethod
    def _badge_style(action: str) -> tuple[str, str]:
        """Zwraca kolory tła i tekstu etykiety decyzji."""

        styles = {
            "DOKUPUJ ZGODNIE Z PLANEM": (
                "#DFF3E6",
                "#0A6B2D",
            ),
            "TRZYMAJ": (
                "#DFF3E6",
                "#0A6B2D",
            ),
            "OBSERWUJ": (
                "#FFF1CC",
                "#8A5200",
            ),
            "NIE ZWIĘKSZAJ": (
                "#F9DDDD",
                "#A61F1F",
            ),
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": (
                "#F9DDDD",
                "#A61F1F",
            ),
        }

        return styles.get(
            action,
            (
                "#DCEBFA",
                "#0F5C9D",
            ),
        )
