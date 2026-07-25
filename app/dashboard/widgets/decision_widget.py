"""
Decision Widget
===============

Widget prezentujący najważniejsze decyzje inwestycyjne
na dashboardzie Inwestora 4.0.
"""

import tkinter as tk
from tkinter import ttk

from app.core.services.decision_service import DashboardDecision
from app.intelligence.dashboard_intelligence import DashboardData
from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.dashboard.widgets.scrollable_frame import ScrollableFrame


class DecisionWidget(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """
    Prezentuje przewijaną listę najważniejszych decyzji dnia.

    Widget prezentuje decyzje dostarczone przez wspólny model
    DashboardData.
    """

    def __init__(self, parent):
        self._set_dashboard_theme()

        super().__init__(
            parent,
            text="🎯 DECYZJE DNIA",
            padding=self.spacing.panel,
        )

        self._last_decisions: list[DashboardDecision] | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        self.scrollable = ScrollableFrame(
            self,
            canvas_height=220,
        )
        self.scrollable.grid(
            row=0,
            column=0,
            sticky="nsew",
        )

        self.content_frame = self.scrollable.content

        self._show_message("Ładowanie decyzji…")

    def on_theme_changed(self, mode: str) -> None:
        """
        Aktualizuje wygląd widgetu bez ponownego pobierania danych.
        """

        self._set_dashboard_theme(mode)

        self.configure(
            padding=self.spacing.panel,
        )

        scrollable_theme_hook = getattr(
            self.scrollable,
            "on_theme_changed",
            None,
        )

        if callable(scrollable_theme_hook):
            scrollable_theme_hook(mode)

        if self._last_decisions is None:
            self._show_message("Ładowanie decyzji…")
        else:
            self._show_decisions(self._last_decisions)

    def refresh(
        self,
        dashboard_data: DashboardData,
    ) -> None:
        """Wyświetla decyzje ze wspólnego modelu Dashboardu."""

        self._last_decisions = list(
            dashboard_data.decisions
        )
        self._show_decisions(
            self._last_decisions
        )

    def _show_decisions(
        self,
        decisions: list[DashboardDecision],
    ) -> None:
        """Wyświetla wynik zadania w głównym wątku GUI."""

        self._clear_content()

        if not decisions:
            self._create_message_label(
                "Brak decyzji wymagających prezentacji."
            )
            self._refresh_layout()
            return

        for row_number, decision in enumerate(decisions):
            item_frame = ttk.Frame(
                self.content_frame,
                padding=(
                    self.spacing.compact,
                    self.spacing.block,
                ),
            )
            item_frame.grid(
                row=row_number * 2,
                column=0,
                sticky="ew",
            )
            item_frame.columnconfigure(0, weight=1)

            badge_bg, badge_fg = self._badge_style(
                decision.action
            )

            badge_label = tk.Label(
                item_frame,
                text=f" {decision.action} ",
                font=self.fonts.body_bold,
                background=badge_bg,
                foreground=badge_fg,
                padx=self.spacing.badge_x,
                pady=self.spacing.tiny,
                borderwidth=0,
            )
            badge_label.grid(
                row=0,
                column=0,
                sticky="w",
                pady=self.spacing.compact_bottom,
            )

            company_text = decision.ticker

            if (
                decision.company_name
                and decision.company_name != decision.ticker
            ):
                company_text = (
                    f"{decision.ticker} — "
                    f"{decision.company_name}"
                )

            ttk.Label(
                item_frame,
                text=company_text,
                font=self.fonts.section_title,
                anchor="w",
            ).grid(
                row=1,
                column=0,
                sticky="ew",
                pady=(self.spacing.badge_y, 0),
            )

            reason_label = ttk.Label(
                item_frame,
                text=decision.reason,
                font=self.fonts.body,
                anchor="w",
                justify="left",
            )
            reason_label.grid(
                row=2,
                column=0,
                sticky="ew",
                pady=(self.spacing.tiny, 0),
            )

            ttk.Label(
                item_frame,
                text=(
                    f"Ocena: {decision.score}  •  "
                    f"Pewność: {decision.confidence}%"
                ),
                font=self.fonts.small,
                anchor="w",
            ).grid(
                row=3,
                column=0,
                sticky="ew",
                pady=(self.spacing.tiny, 0),
            )

            item_frame.bind(
                "<Configure>",
                lambda event, label=reason_label: (
                    label.configure(
                        wraplength=max(
                            event.width - self.spacing.section,
                            160,
                        )
                    )
                ),
            )

            if row_number < len(decisions) - 1:
                separator = tk.Frame(
                    self.content_frame,
                    height=1,
                    background=self.palette.separator,
                    borderwidth=0,
                    highlightthickness=0,
                )
                separator.grid(
                    row=row_number * 2 + 1,
                    column=0,
                    sticky="ew",
                    pady=self.spacing.tiny,
                )

        self._refresh_layout()

    def _show_error(self, error: Exception) -> None:
        """Wyświetla informację o błędzie pobierania decyzji."""

        self._show_message(
            "Nie udało się załadować decyzji.\n"
            f"{error}"
        )

    def _show_message(self, text: str) -> None:
        """Czyści listę i wyświetla pojedynczy komunikat."""

        self._clear_content()
        self._create_message_label(text)
        self._refresh_layout()

    def _create_message_label(self, text: str) -> None:
        """Tworzy etykietę stanu, pustej listy lub błędu."""

        ttk.Label(
            self.content_frame,
            text=text,
            anchor="w",
            justify="left",
        ).grid(
            row=0,
            column=0,
            sticky="ew",
            padx=self.spacing.compact,
            pady=self.spacing.compact,
        )

    def _clear_content(self) -> None:
        """Usuwa aktualną zawartość panelu."""

        for widget in self.content_frame.winfo_children():
            widget.destroy()

    def _refresh_layout(self) -> None:
        """Aktualizuje układ i zakres przewijania panelu."""

        self.scrollable.scroll_to_top()
        self.after_idle(
            self.scrollable.refresh_scrollregion
        )

    def _action_style(
        self,
        action: str,
    ) -> tuple[str, str]:
        """Zwraca ikonę i kolor właściwy dla decyzji."""

        styles = {
            "DOKUPUJ ZGODNIE Z PLANEM": (
                "🟢",
                self.status_colors.ok_fg,
            ),
            "TRZYMAJ": (
                "✓",
                self.status_colors.ok_fg,
            ),
            "OBSERWUJ": (
                "🟡",
                self.status_colors.attention_fg,
            ),
            "NIE ZWIĘKSZAJ": (
                "🔴",
                self.status_colors.critical_fg,
            ),
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": (
                "🔴",
                self.status_colors.critical_fg,
            ),
        }

        return styles.get(
            action,
            (
                "ℹ",
                self.status_colors.info_fg,
            ),
        )

    def _badge_style(
        self,
        action: str,
    ) -> tuple[str, str]:
        """Zwraca kolory tła i tekstu etykiety decyzji."""

        styles = {
            "DOKUPUJ ZGODNIE Z PLANEM": (
                self.badges.positive_bg,
                self.badges.positive_fg,
            ),
            "TRZYMAJ": (
                self.badges.positive_bg,
                self.badges.positive_fg,
            ),
            "OBSERWUJ": (
                self.badges.warning_bg,
                self.badges.warning_fg,
            ),
            "NIE ZWIĘKSZAJ": (
                self.badges.negative_bg,
                self.badges.negative_fg,
            ),
            "ROZWAŻ CZĘŚCIOWĄ REDUKCJĘ": (
                self.badges.negative_bg,
                self.badges.negative_fg,
            ),
        }

        return styles.get(
            action,
            (
                self.badges.info_bg,
                self.badges.info_fg,
            ),
        )
