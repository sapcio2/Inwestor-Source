from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from app.core.services.recommendation_level import (
    RecommendationLevel,
)
from app.dashboard.presenters.decision_panel_presenter import (
    decision_panel_presenter,
)
from app.dashboard.widgets.theme_support import DashboardThemeMixin
from app.intelligence.central_decision_engine import (
    central_decision_engine,
)

if TYPE_CHECKING:
    from app.intelligence.dashboard_intelligence import DashboardData


class CentralDecisionPanel(
    DashboardThemeMixin,
    ttk.LabelFrame,
):
    """Główny panel decyzyjny Dashboardu Inwestora 4.0."""

    def __init__(self, parent):
        self._set_dashboard_theme("light")

        super().__init__(
            parent,
            text="🤖 AI Command Center",
            padding=(
                self.spacing.page + self.spacing.tiny,
                self.spacing.section,
            ),
        )

        self._recommendation_level: str | None = None
        self.presenter = decision_panel_presenter

        self.columnconfigure(0, weight=1)

        # --------------------------------------------------------------
        # Nagłówek AI Command Center
        # --------------------------------------------------------------
        self.command_header = ttk.Frame(self)
        self.command_header.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.command_header.columnconfigure(0, weight=1)

        self.command_title_label = ttk.Label(
            self.command_header,
            text="🤖 AI COMMAND CENTER",
            font=self.fonts.decision_title,
            anchor="w",
        )
        self.command_title_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.command_subtitle_label = ttk.Label(
            self.command_header,
            text="Strategia inwestycyjna na dziś",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.command_subtitle_label.grid(
            row=1,
            column=0,
            sticky="w",
            pady=(self.spacing.badge_y, 0),
        )

        # --------------------------------------------------------------
        # Główne podsumowanie AI
        # --------------------------------------------------------------
        self.ai_summary_caption = ttk.Label(
            self,
            text="🧠 PODSUMOWANIE AI",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.ai_summary_caption.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, self.spacing.compact),
        )

        self.ai_summary_label = tk.Label(
            self,
            font=self.fonts.body_bold,
            anchor="w",
            justify="left",
            padx=self.spacing.panel,
            pady=self.spacing.card_y,
            borderwidth=0,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )
        self.ai_summary_label.grid(
            row=2,
            column=0,
            sticky="ew",
        )

        # --------------------------------------------------------------
        # Rekomendacja i ocena
        # --------------------------------------------------------------
        self.decision_frame = ttk.Frame(self)
        self.decision_frame.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, 0),
        )
        self.decision_frame.columnconfigure(0, weight=1)

        self.header_frame = ttk.Frame(self.decision_frame)
        self.header_frame.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.header_frame.columnconfigure(0, weight=1)

        self.title_label = ttk.Label(
            self.header_frame,
            font=self.fonts.decision_title,
            anchor="w",
        )
        self.title_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.score_label = ttk.Label(
            self.header_frame,
            font=self.fonts.decision_title,
            anchor="e",
        )
        self.score_label.grid(
            row=0,
            column=1,
            sticky="e",
            padx=(12, 0),
        )

        self.score_canvas = tk.Canvas(
            self.decision_frame,
            height=18,
            highlightthickness=0,
            bd=0,
        )
        self.score_canvas.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(9, 0),
        )

        self.score_status_label = ttk.Label(
            self.decision_frame,
            font=self.fonts.small_bold,
            anchor="e",
        )
        self.score_status_label.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(self.spacing.badge_y, 0),
        )

        # --------------------------------------------------------------
        # Miejsce na Explainability UI (RC1.30.0b.2b)
        # --------------------------------------------------------------
        self.metrics_frame = ttk.Frame(self)
        self.metrics_frame.grid(
            row=4,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, 0),
        )
        self.metrics_frame.columnconfigure(0, weight=1)
        self.metrics_frame.columnconfigure(1, weight=1)

        self.confidence_frame = ttk.Frame(
            self.metrics_frame,
            padding=(
                self.spacing.panel,
                self.spacing.compact,
            ),
        )
        self.confidence_frame.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, self.spacing.compact),
        )

        self.confidence_caption_label = ttk.Label(
            self.confidence_frame,
            text="PEWNOŚĆ AI",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.confidence_caption_label.pack(
            anchor="w",
        )

        self.confidence_value_label = ttk.Label(
            self.confidence_frame,
            text="—",
            font=self.fonts.section_title,
            anchor="w",
        )
        self.confidence_value_label.pack(
            anchor="w",
            pady=(self.spacing.badge_y, 0),
        )

        self.risk_frame = ttk.Frame(
            self.metrics_frame,
            padding=(
                self.spacing.panel,
                self.spacing.compact,
            ),
        )
        self.risk_frame.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=(self.spacing.compact, 0),
        )

        self.risk_caption_label = ttk.Label(
            self.risk_frame,
            text="RYZYKO",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.risk_caption_label.pack(
            anchor="w",
        )

        self.risk_value_label = ttk.Label(
            self.risk_frame,
            text="—",
            font=self.fonts.section_title,
            anchor="w",
        )
        self.risk_value_label.pack(
            anchor="w",
            pady=(self.spacing.badge_y, 0),
        )

        # --------------------------------------------------------------
        # Priorytet dnia
        # --------------------------------------------------------------
        self.focus_card = ttk.Frame(
            self,
            padding=(
                self.spacing.panel,
                self.spacing.card_y,
            ),
        )
        self.focus_card.grid(
            row=5,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, 0),
        )
        self.focus_card.columnconfigure(0, weight=1)

        self.focus_frame = ttk.Frame(self.focus_card)
        self.focus_frame.grid(
            row=0,
            column=0,
            sticky="ew",
        )
        self.focus_frame.columnconfigure(1, weight=1)

        self.focus_caption_label = ttk.Label(
            self.focus_frame,
            text="🎯 PRIORYTET DNIA",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.focus_caption_label.grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.focus_ticker_label = ttk.Label(
            self.focus_frame,
            font=self.fonts.section_title,
            anchor="e",
        )
        self.focus_ticker_label.grid(
            row=0,
            column=1,
            sticky="e",
            padx=(10, 0),
        )

        self.summary_caption = ttk.Label(
            self.focus_card,
            text="🔴 GŁÓWNY PROBLEM",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.summary_caption.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(
                self.spacing.card_y,
                self.spacing.compact,
            ),
        )

        self.summary_label = tk.Label(
            self.focus_card,
            font=self.fonts.section_title,
            anchor="w",
            justify="left",
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            borderwidth=0,
        )
        self.summary_label.grid(
            row=2,
            column=0,
            sticky="ew",
        )

        # --------------------------------------------------------------
        # Zadania na dziś
        # --------------------------------------------------------------
        self.priorities_section = ttk.Frame(self)
        self.priorities_section.grid(
            row=6,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, 0),
        )
        self.priorities_section.columnconfigure(0, weight=1)

        self.priorities_caption = ttk.Label(
            self.priorities_section,
            text="🎯 ZADANIA NA DZIŚ",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.priorities_caption.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, self.spacing.compact),
        )

        self.priorities_frame = ttk.Frame(
            self.priorities_section,
        )
        self.priorities_frame.grid(
            row=1,
            column=0,
            sticky="ew",
        )
        self.priorities_frame.columnconfigure(0, weight=1)

        self.priority_labels = []

        card_definitions = [
            {
                "caption": "🔴  KRYTYCZNE",
                "foreground": self.cards.critical_fg,
                "background": self.cards.critical_bg,
            },
            {
                "caption": "🟠  WAŻNE",
                "foreground": self.cards.important_fg,
                "background": self.cards.important_bg,
            },
            {
                "caption": "🟡  DO WYKONANIA",
                "foreground": self.cards.action_fg,
                "background": self.cards.action_bg,
            },
        ]

        for row, card in enumerate(card_definitions):
            label = tk.Label(
                self.priorities_frame,
                font=self.fonts.body_bold,
                anchor="w",
                justify="left",
                padx=self.spacing.panel,
                pady=self.spacing.compact + 1,
                borderwidth=0,
                foreground=card["foreground"],
                background=card["background"],
            )
            label.grid(
                row=row,
                column=0,
                sticky="ew",
                pady=(
                    0,
                    self.spacing.compact
                    if row < 2
                    else 0,
                ),
            )

            self.priority_labels.append(
                {
                    "widget": label,
                    "caption": card["caption"],
                }
            )

        # --------------------------------------------------------------
        # Komentarz asystenta
        # --------------------------------------------------------------
        self.assistant_section = ttk.Frame(self)
        self.assistant_section.grid(
            row=7,
            column=0,
            sticky="ew",
            pady=(self.spacing.panel, 0),
        )
        self.assistant_section.columnconfigure(0, weight=1)

        self.assistant_caption = ttk.Label(
            self.assistant_section,
            text="🤖 KOMENTARZ AI",
            font=self.fonts.small_bold,
            anchor="w",
        )
        self.assistant_caption.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, self.spacing.compact),
        )

        self.assistant_label = tk.Label(
            self.assistant_section,
            font=self.fonts.body,
            anchor="w",
            justify="left",
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            borderwidth=0,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )
        self.assistant_label.grid(
            row=1,
            column=0,
            sticky="ew",
        )

        self.bind(
            "<Configure>",
            self._update_wraplength,
        )

        self.refresh()

    def on_theme_changed(
        self,
        mode: str,
    ) -> None:
        """Zmienia wygląd panelu bez ponownego pobierania danych."""

        self._set_dashboard_theme(mode)

        self.configure(
            padding=(
                self.spacing.page + self.spacing.tiny,
                self.spacing.section,
            ),
        )

        self.command_title_label.configure(
            font=self.fonts.decision_title,
        )
        self.command_subtitle_label.configure(
            font=self.fonts.small_bold,
        )
        self.ai_summary_caption.configure(
            font=self.fonts.small_bold,
        )
        self.ai_summary_label.configure(
            font=self.fonts.body_bold,
            padx=self.spacing.panel,
            pady=self.spacing.card_y,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )
        self.title_label.configure(
            font=self.fonts.decision_title,
        )
        self.score_label.configure(
            font=self.fonts.decision_title,
        )
        self.score_status_label.configure(
            font=self.fonts.small_bold,
        )
        self.confidence_caption_label.configure(
            font=self.fonts.small_bold,
        )
        self.confidence_value_label.configure(
            font=self.fonts.section_title,
        )
        self.risk_caption_label.configure(
            font=self.fonts.small_bold,
        )
        self.risk_value_label.configure(
            font=self.fonts.section_title,
        )
        self.focus_caption_label.configure(
            font=self.fonts.small_bold,
        )
        self.focus_ticker_label.configure(
            font=self.fonts.section_title,
        )
        self.summary_caption.configure(
            font=self.fonts.small_bold,
        )
        self.priorities_caption.configure(
            font=self.fonts.small_bold,
        )
        self.assistant_caption.configure(
            font=self.fonts.small_bold,
        )

        level_styles = {
            RecommendationLevel.BUY: (
                self.status_colors.ok_fg,
                self.status_colors.ok_bg,
            ),
            RecommendationLevel.WAIT: (
                self.status_colors.attention_fg,
                self.status_colors.attention_bg,
            ),
            RecommendationLevel.STOP: (
                self.status_colors.critical_fg,
                self.status_colors.critical_bg,
            ),
        }

        summary_foreground, summary_background = (
            level_styles.get(
                self._recommendation_level,
                (
                    self.status_colors.info_fg,
                    self.status_colors.info_bg,
                ),
            )
        )

        self.summary_label.configure(
            font=self.fonts.section_title,
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            foreground=summary_foreground,
            background=summary_background,
        )
        self.assistant_label.configure(
            font=self.fonts.body,
            padx=self.spacing.panel,
            pady=self.spacing.card_y - 1,
            foreground=self.cards.assistant_fg,
            background=self.cards.assistant_bg,
        )

        card_styles = (
            (
                self.cards.critical_fg,
                self.cards.critical_bg,
            ),
            (
                self.cards.important_fg,
                self.cards.important_bg,
            ),
            (
                self.cards.action_fg,
                self.cards.action_bg,
            ),
        )

        for priority, (
            foreground,
            background,
        ) in zip(
            self.priority_labels,
            card_styles,
            strict=True,
        ):
            priority["widget"].configure(
                font=self.fonts.body_bold,
                padx=self.spacing.panel,
                pady=self.spacing.compact + 1,
                foreground=foreground,
                background=background,
            )

        self.score_canvas.configure(
            background=self.palette.background,
        )

        try:
            score = int(
                self.score_label.cget("text").split("/")[0]
            )
        except (TypeError, ValueError, IndexError):
            return

        self._draw_score_bar(score)

    def _update_wraplength(self, event):
        """Dopasowuje tekst i pasek do szerokości panelu."""

        text_width = max(event.width - 48, 220)

        self.ai_summary_label.configure(
            wraplength=text_width - 20,
        )

        self.summary_label.configure(
            wraplength=text_width - 2 * self.spacing.panel,
        )

        self.assistant_label.configure(
            wraplength=text_width - 20,
        )

        for priority in self.priority_labels:
            priority["widget"].configure(
                wraplength=text_width - 20,
            )

        try:
            score = int(
                self.score_label.cget("text").split("/")[0]
            )
            self._draw_score_bar(score)
        except (TypeError, ValueError, IndexError):
            pass

    def _draw_score_bar(self, score: int):
        """Rysuje kolorowy pasek oceny portfela."""

        self.score_canvas.delete("all")

        width = max(
            self.score_canvas.winfo_width(),
            300,
        )
        height = 18

        if score <= 30:
            color = self.status_colors.critical_fg
        elif score <= 70:
            color = self.status_colors.attention_fg
        else:
            color = self.status_colors.ok_fg

        self.score_canvas.create_rectangle(
            0,
            0,
            width,
            height,
            fill=self.cards.score_track_bg,
            outline="",
        )

        filled_width = (
            width * max(0, min(score, 100)) / 100
        )

        self.score_canvas.create_rectangle(
            0,
            0,
            filled_width,
            height,
            fill=color,
            outline="",
        )

    def _find_warning(
        self,
        warnings: list[str],
        phrase: str,
    ) -> str | None:
        """Zachowuje zgodność z dotychczasowym API panelu."""

        return self.presenter.find_warning(warnings, phrase)

    def _shorten_summary(self, summary: str) -> str:
        """Zachowuje zgodność z dotychczasowym API panelu."""

        return self.presenter.shorten_summary(summary)

    def _get_score_status(self, score: int) -> str:
        """Zachowuje zgodność z dotychczasowym API panelu."""

        return self.presenter.get_score_status(score)

    def _build_priorities(self, recommendation) -> list[str]:
        """Zachowuje zgodność z dotychczasowym API panelu."""

        return self.presenter.build_priorities(recommendation)

    def _build_assistant_comment(
        self,
        recommendation,
    ) -> str:
        """Zachowuje zgodność z dotychczasowym API panelu."""

        return self.presenter.build_assistant_comment(recommendation)

    def refresh(
        self,
        data: DashboardData | None = None,
    ) -> None:
        """
        Odświeża panel decyzji.

        Jeśli przekazano DashboardData, panel korzysta ze wspólnego
        modelu Dashboardu. Bez argumentu zachowuje dotychczasowy
        sposób pobierania rekomendacji.
        """

        if data is None:
            recommendation = central_decision_engine.build()
        else:
            recommendation = data.recommendation

        if recommendation is None:
            self._recommendation_level = None

            self.title_label.configure(
                text="ℹ Brak rekomendacji",
                foreground=self.status_colors.info_fg,
            )
            self.score_label.configure(
                text="--",
                foreground=self.status_colors.info_fg,
            )
            self.score_status_label.configure(
                text="Brak danych",
                foreground=self.status_colors.info_fg,
            )
            self.ai_summary_label.configure(
                text="Brak danych do przygotowania podsumowania AI.",
            )
            self.confidence_value_label.configure(
                text="Brak oceny",
                foreground=self.status_colors.info_fg,
            )
            self.risk_value_label.configure(
                text="Brak oceny",
                foreground=self.status_colors.info_fg,
            )
            self.summary_caption.configure(
                text="ℹ INFORMACJA",
            )
            self.summary_label.configure(
                text="Nie udało się zbudować rekomendacji dnia.",
                foreground=self.status_colors.info_fg,
                background=self.status_colors.info_bg,
            )
            return

        view = self.presenter.present(recommendation)
        self._recommendation_level = view.level

        level_styles = {
            "ok": {
                "color": self.status_colors.ok_fg,
                "background": self.status_colors.ok_bg,
            },
            "attention": {
                "color": self.status_colors.attention_fg,
                "background": self.status_colors.attention_bg,
            },
            "critical": {
                "color": self.status_colors.critical_fg,
                "background": self.status_colors.critical_bg,
            },
            "info": {
                "color": self.status_colors.info_fg,
                "background": self.status_colors.info_bg,
            },
        }
        style = level_styles[view.style_key]

        self.ai_summary_label.configure(
            text=view.assistant_summary,
        )
        self.confidence_value_label.configure(
            text=view.confidence_label,
            foreground=style["color"],
        )
        self.risk_value_label.configure(
            text=view.risk_label,
            foreground=style["color"],
        )
        self.title_label.configure(
            text=view.title_text,
            foreground=style["color"],
        )
        self.score_label.configure(
            text=view.score_text,
            foreground=style["color"],
        )
        self.score_status_label.configure(
            text=view.score_status,
            foreground=style["color"],
        )
        self.focus_ticker_label.configure(
            text=view.focus_ticker,
            foreground=style["color"],
        )
        self.summary_caption.configure(
            text=view.summary_caption,
        )
        self.summary_label.configure(
            text=view.summary_text,
            foreground=style["color"],
            background=style["background"],
        )

        for index, priority in enumerate(self.priority_labels):
            priority["widget"].configure(
                text=(
                    f"{priority['caption']}\n"
                    f"{view.priorities[index]}"
                )
            )

        self.assistant_label.configure(
            text=view.assistant_comment,
        )

        self.after(
            20,
            lambda: self._draw_score_bar(recommendation.score),
        )
